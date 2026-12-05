use std::collections::{HashMap, HashSet};
use std::env;
use std::fs::{File, OpenOptions};
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode, Output, Stdio};
use std::thread;
use std::time::{Duration, Instant};

const RETRY_PAUSE: Duration = Duration::from_secs(2);

#[derive(Clone, Copy, Debug, Eq, Hash, PartialEq)]
pub enum Gpu {
    A10040,
    L4,
    G4,
    A10080,
    H100,
}

const GPU_SLOTS: [Gpu; 5] = [Gpu::A10040, Gpu::L4, Gpu::G4, Gpu::A10080, Gpu::H100];

impl Gpu {
    fn label(self) -> &'static str {
        match self {
            Self::A10040 => "A100-40GB",
            Self::A10080 => "A100-80GB",
            _ => self.selector(),
        }
    }

    fn session(self) -> &'static str {
        match self {
            Self::A10040 => "a1-a100-std",
            Self::L4 => "a1-l4",
            Self::G4 => "a1-g4",
            Self::A10080 => "a1-a100-hm",
            Self::H100 => "a1-h100",
        }
    }

    fn selector(self) -> &'static str {
        match self {
            Self::A10040 | Self::A10080 => "A100",
            Self::L4 => "L4",
            Self::G4 => "G4",
            Self::H100 => "H100",
        }
    }

    fn request(self) -> Vec<&'static str> {
        let mut args = vec!["new", "-s", self.session(), "--gpu", self.selector()];
        if self == Self::A10080 {
            args.push("--high-mem");
        }
        args
    }
}

#[derive(Clone, Copy, Debug)]
enum Failure {
    Temporary(&'static str),
    RateLimited,
    AcceleratorRejected,
    Fatal(&'static str),
}

fn colab(cli: &Path, args: &[&str]) -> Result<Output, String> {
    Command::new(cli)
        .args(args)
        .env("COLAB_CLI_ASSIGN_RETRIES", "0")
        .env("COLAB_CLI_REQUEST_TIMEOUT", "55")
        .stdin(Stdio::null())
        .output()
        .map_err(|error| format!("Could not run Colab CLI: {error}"))
}

fn classify(output: &Output) -> Failure {
    // CLI errors may contain OAuth URLs. Log recognized reasons only.
    let message = format!(
        "{}\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    )
    .to_ascii_lowercase();
    for (patterns, failure) in [
        (
            &[
                "authorization code",
                "invalid_grant",
                "unauthorized",
                "http 401",
                "401 client error",
            ][..],
            Failure::Fatal("Colab authorization required or expired"),
        ),
        (
            &["forbidden", "http 403", "403 client error"],
            Failure::Fatal("Colab access forbidden"),
        ),
        (
            &["too many requests", "http 429", "429 client error"],
            Failure::RateLimited,
        ),
        (
            &["backend rejected accelerator"],
            Failure::AcceleratorRejected,
        ),
        (
            &["http 503", "service unavailable", "temporarily unavailable"],
            Failure::Temporary("HTTP 503"),
        ),
        (&["http 502", "bad gateway"], Failure::Temporary("HTTP 502")),
        (
            &["http 504", "gateway timeout"],
            Failure::Temporary("HTTP 504"),
        ),
        (
            &["allocation refused", "precondition failed", "http 412"],
            Failure::Temporary("capacity or usage limit"),
        ),
        (
            &[
                "proxyerror",
                "cannot connect to proxy",
                "proxy authentication required",
            ],
            Failure::Temporary("proxy connection failed"),
        ),
        (
            &[
                "nameresolutionerror",
                "getaddrinfo failed",
                "name or service not known",
                "nodename nor servname",
            ],
            Failure::Temporary("DNS resolution failed"),
        ),
        (
            &["sslerror", "certificate verify failed", "tls handshake"],
            Failure::Temporary("TLS connection failed"),
        ),
        (
            &["readtimeout", "read timed out"],
            Failure::Temporary("Colab response timed out"),
        ),
        (
            &["connecttimeout", "connect timed out"],
            Failure::Temporary("connection timed out"),
        ),
        (
            &[
                "connectionreseterror",
                "remotedisconnected",
                "connection reset",
                "remote end closed connection",
            ],
            Failure::Temporary("connection interrupted"),
        ),
        (
            &["connectionrefusederror", "connection refused"],
            Failure::Temporary("connection refused"),
        ),
        (
            &["timed out", "connectionerror"],
            Failure::Temporary("transport error"),
        ),
    ] {
        if patterns.iter().any(|pattern| message.contains(pattern)) {
            return failure;
        }
    }
    Failure::Fatal("unexpected Colab CLI error")
}

struct Assignment {
    session: String,
    endpoint: String,
    accelerator: String,
}

fn parse_sessions(listing: &str) -> Result<Vec<Assignment>, String> {
    let mut assignments = Vec::new();
    for line in listing.lines() {
        let Some((session, details)) = line
            .trim()
            .strip_prefix('[')
            .and_then(|line| line.split_once("] "))
        else {
            continue;
        };
        let mut fields = details.split(" | ");
        let endpoint = fields.next().unwrap_or_default();
        if let Some(accelerator) = fields.find_map(|field| field.strip_prefix("Hardware: ")) {
            assignments.push(Assignment {
                session: session.to_owned(),
                endpoint: endpoint.to_owned(),
                accelerator: accelerator.to_owned(),
            });
        }
    }
    if assignments.is_empty()
        && !listing
            .lines()
            .any(|line| line.trim() == "[colab] No active sessions found on server.")
    {
        return Err("Unrecognized output from colab sessions".into());
    }
    Ok(assignments)
}

fn rate_limit(delay_secs: &mut u64) {
    println!("Colab rate limited the request. Both profiles will wait {delay_secs}s.");
    thread::sleep(Duration::from_secs(*delay_secs));
    *delay_secs = (*delay_secs * 2).min(300);
}

fn sessions(cli: &Path, delay: &mut u64) -> Result<Option<Vec<Assignment>>, String> {
    let started = Instant::now();
    let output = colab(cli, &["sessions"])?;
    if output.status.success() {
        return parse_sessions(&String::from_utf8_lossy(&output.stdout)).map(Some);
    }
    match classify(&output) {
        Failure::RateLimited => rate_limit(delay),
        Failure::Temporary(reason) => println!(
            "Colab session lookup failed ({reason}, {:.1}s elapsed); will retry",
            started.elapsed().as_secs_f64()
        ),
        Failure::Fatal(reason) => return Err(format!("Session lookup failed: {reason}")),
        Failure::AcceleratorRejected => return Err("Session lookup rejected".into()),
    }
    Ok(None)
}

fn parse_a100(output: &str) -> Option<(Gpu, u32)> {
    let mut cards = output.lines().filter_map(|line| {
        let (model, memory) = line.split_once(',')?;
        let memory = memory.trim().parse::<u32>().ok()?;
        model.contains("A100").then_some(memory)
    });
    let memory = cards.next()?;
    if cards.next().is_some() {
        return None;
    }
    match memory {
        38_000..=44_000 => Some((Gpu::A10040, memory)),
        76_000..=88_000 => Some((Gpu::A10080, memory)),
        _ => None,
    }
}

fn try_probe_a100(cli: &Path, session: &str, delay: &mut u64) -> Result<Option<Gpu>, String> {
    let output = colab(
        cli,
        &[
            "ssh",
            "-s",
            session,
            "--",
            "nvidia-smi",
            "--query-gpu=name,memory.total",
            "--format=csv,noheader,nounits",
        ],
    )?;
    if output.status.success() {
        if let Some((gpu, memory)) = parse_a100(&String::from_utf8_lossy(&output.stdout)) {
            println!("Verified {session}: {} ({memory} MiB)", gpu.label());
            return Ok(Some(gpu));
        }
    } else if matches!(classify(&output), Failure::RateLimited) {
        rate_limit(delay);
    }
    Ok(None)
}

fn probe_a100(cli: &Path, session: &str, delay: &mut u64) -> Result<Gpu, String> {
    for attempt in 0..3 {
        if let Some(gpu) = try_probe_a100(cli, session, delay)? {
            return Ok(gpu);
        }
        if attempt < 2 {
            thread::sleep(RETRY_PAUSE);
        }
    }
    Err(format!(
        "HELD {session}: A100 assigned, VRAM verification unavailable"
    ))
}

fn ready_session<'a>(
    cli: &Path,
    wanted: &[Gpu],
    active: &'a [Assignment],
    a100_cache: &mut HashMap<String, Gpu>,
    delay: &mut u64,
) -> Result<Option<(&'a str, Gpu)>, String> {
    let wants_a100 = wanted
        .iter()
        .any(|gpu| matches!(gpu, Gpu::A10040 | Gpu::A10080));
    let mut ready = None;
    let mut priority = wanted.len();
    for assignment in active {
        let Some(slot) = GPU_SLOTS
            .into_iter()
            .find(|gpu| gpu.session() == assignment.session)
        else {
            // Existing sessions outside the two profiles are left alone.
            continue;
        };
        let actual = match assignment.accelerator.as_str() {
            "L4" => Gpu::L4,
            "G4" => Gpu::G4,
            "H100" => Gpu::H100,
            "A100" if wants_a100 => {
                if let Some(gpu) = a100_cache.get(&assignment.endpoint) {
                    *gpu
                } else {
                    let gpu = probe_a100(cli, &assignment.session, delay)?;
                    a100_cache.insert(assignment.endpoint.clone(), gpu);
                    report_a100_mismatch(&assignment.session, slot, gpu);
                    gpu
                }
            }
            _ => continue,
        };
        if let Some(rank) = wanted.iter().position(|gpu| *gpu == actual) {
            if rank < priority {
                priority = rank;
                ready = Some((assignment.session.as_str(), actual));
            }
        }
    }
    Ok(ready)
}

fn lock_file(name: &str) -> Result<File, String> {
    OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(false)
        .open(env::temp_dir().join(name))
        .map_err(|error| format!("Could not open {name}: {error}"))
}

fn report_ready(session: &str, gpu: Gpu) {
    println!("READY {session} {}", gpu.label());
}

fn report_a100_mismatch(session: &str, requested: Gpu, actual: Gpu) {
    if actual != requested {
        println!(
            "HELD {session} {} (assigned to {} slot)",
            actual.label(),
            requested.label()
        );
    }
}

fn claim(cli: &Path, wanted: &[Gpu]) -> Result<(), String> {
    let profile_lock = lock_file(&format!("a1-colab-claim-{}.lock", wanted[0].session()))?;
    profile_lock
        .try_lock()
        .map_err(|error| format!("This profile is already running: {error}"))?;
    let mut a100_cache = HashMap::new();
    let mut rejected = HashSet::new();
    let mut delay = 30;
    let mut lookup_pause = RETRY_PAUSE;
    let mut cursor = 0;
    let mut awaiting = None;

    loop {
        // Both profiles may run, but Colab allocation and CLI state writes are serialized.
        let allocation_lock = lock_file("a1-colab-claim.lock")?;
        allocation_lock
            .lock()
            .map_err(|error| format!("Could not obtain allocation lock: {error}"))?;
        let Some(active) = sessions(cli, &mut delay)? else {
            drop(allocation_lock);
            thread::sleep(lookup_pause);
            lookup_pause = (lookup_pause * 2).min(Duration::from_secs(16));
            continue;
        };
        if lookup_pause != RETRY_PAUSE {
            println!("Colab session lookup recovered; resuming allocation checks");
            lookup_pause = RETRY_PAUSE;
        }
        if let Some((session, checks)) = awaiting {
            if !active.iter().any(|a| a.session == session) {
                if checks == 2 {
                    return Err(format!("Colab accepted {session}, but the active assignment could not be confirmed"));
                }
                awaiting = Some((session, checks + 1));
                drop(allocation_lock);
                thread::sleep(RETRY_PAUSE);
                continue;
            }
            awaiting = None;
        }
        if let Some((session, gpu)) =
            ready_session(cli, wanted, &active, &mut a100_cache, &mut delay)?
        {
            report_ready(session, gpu);
            return Ok(());
        }
        if active.iter().any(|a| a.session == "?") {
            return Err("Colab reports an unnamed active allocation. Inspect colab sessions before another request.".into());
        }
        let next = (0..wanted.len())
            .map(|offset| (cursor + offset) % wanted.len())
            .find(|&i| {
                !rejected.contains(&wanted[i])
                    && !active.iter().any(|a| a.session == wanted[i].session())
            });
        let Some(i) = next else {
            return Err(
                "All slots for this profile are occupied or rejected by the account.".into(),
            );
        };
        let gpu = wanted[i];
        cursor = (i + 1) % wanted.len();
        println!("Requesting {} for {}", gpu.label(), gpu.session());
        let started = Instant::now();
        let output = colab(cli, &gpu.request())?;
        if output.status.success() {
            println!(
                "Assigned {} ({:.1}s elapsed); verifying",
                gpu.session(),
                started.elapsed().as_secs_f64()
            );
            // The official CLI saves the session before printing this marker.
            // A successful SSH probe confirms both the assignment and the actual VRAM.
            if matches!(gpu, Gpu::A10040 | Gpu::A10080)
                && String::from_utf8_lossy(&output.stdout)
                    .lines()
                    .any(|line| line.trim() == "[colab] Session READY.")
            {
                if let Some(actual) = try_probe_a100(cli, gpu.session(), &mut delay)?
                    .filter(|actual| wanted.contains(actual))
                {
                    report_a100_mismatch(gpu.session(), gpu, actual);
                    report_ready(gpu.session(), actual);
                    return Ok(());
                }
            }
            awaiting = Some((gpu.session(), 0));
            drop(allocation_lock);
            continue;
        }
        match classify(&output) {
            Failure::RateLimited => rate_limit(&mut delay),
            Failure::Temporary(reason) => println!(
                "{} request failed ({reason}, {:.1}s elapsed)",
                gpu.label(),
                started.elapsed().as_secs_f64()
            ),
            Failure::AcceleratorRejected => {
                println!("This Colab account rejected {}", gpu.label());
                rejected.insert(gpu);
            }
            Failure::Fatal(reason) => {
                return Err(format!("{} allocation failed: {reason}", gpu.label()))
            }
        }
        drop(allocation_lock);
        thread::sleep(RETRY_PAUSE);
    }
}

pub fn main_for(wanted: &[Gpu]) -> ExitCode {
    let mut arguments = env::args().skip(1);
    if let Some(argument) = arguments.next() {
        if arguments.next().is_some() || !matches!(argument.as_str(), "--plan" | "--help") {
            eprintln!(
                "Usage: run with no arguments to claim, or --plan to print the request order"
            );
            return ExitCode::FAILURE;
        }
        for gpu in wanted {
            println!("{}  colab {}", gpu.label(), gpu.request().join(" "));
        }
        return ExitCode::SUCCESS;
    }
    let cli = env::var_os("A1_COLAB_CLI")
        .map(PathBuf::from)
        .unwrap_or_else(|| "colab".into());
    match claim(&cli, wanted) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
