use std::collections::VecDeque;
use std::env;
use std::fs::OpenOptions;
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode, Output, Stdio};
use std::thread;
use std::time::Duration;

const SESSION: &str = "a1-math";
const GPUS: [&str; 3] = ["G4", "A100", "H100"];

#[derive(Clone, Copy)]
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
    // Print recognized failure reasons only. CLI diagnostics may contain OAuth URLs.
    let message = format!(
        "{}\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    )
    .to_ascii_lowercase();
    for (pattern, failure) in [
        (
            "enter the authorization code",
            Failure::Fatal("Colab authorization required"),
        ),
        (
            "invalid_grant",
            Failure::Fatal("Colab authorization expired"),
        ),
        (
            "unauthorized",
            Failure::Fatal("Colab authorization rejected"),
        ),
        ("forbidden", Failure::Fatal("Colab access forbidden")),
        ("too many requests", Failure::RateLimited),
        ("http 429", Failure::RateLimited),
        ("backend rejected accelerator", Failure::AcceleratorRejected),
        ("http 503", Failure::Temporary("HTTP 503")),
        ("http 502", Failure::Temporary("HTTP 502")),
        ("http 504", Failure::Temporary("HTTP 504")),
        ("service unavailable", Failure::Temporary("HTTP 503")),
        ("bad gateway", Failure::Temporary("HTTP 502")),
        ("gateway timeout", Failure::Temporary("HTTP 504")),
        (
            "allocation refused",
            Failure::Temporary("allocation refused"),
        ),
        ("readtimeout", Failure::Temporary("request timed out")),
        ("timed out", Failure::Temporary("request timed out")),
        ("connectionerror", Failure::Temporary("connection error")),
        ("proxyerror", Failure::Temporary("connection error")),
    ] {
        if message.contains(pattern) {
            return failure;
        }
    }
    Failure::Fatal("unexpected Colab CLI error")
}

fn active_gpu(listing: &str) -> Result<Option<&'static str>, String> {
    let prefix = format!("[{SESSION}] ");
    if let Some(line) = listing.lines().find(|line| line.starts_with(&prefix)) {
        let hardware = line
            .split(" | ")
            .find_map(|field| field.strip_prefix("Hardware: "))
            .ok_or_else(|| format!("Missing hardware description for {SESSION}"))?;
        return GPUS
            .into_iter()
            .find(|gpu| *gpu == hardware)
            .map(Some)
            .ok_or_else(|| format!("{SESSION} already exists with an unsupported accelerator"));
    }

    if listing.lines().any(|line| line.starts_with("[?] ")) {
        return Err("Colab has an active assignment without a local session name".into());
    }
    if listing.lines().any(|line| {
        line == "[colab] No active sessions found on server."
            || (line.starts_with('[') && line.contains(" | Hardware: "))
    }) {
        return Ok(None);
    }
    Err("Unrecognized output from colab sessions".into())
}

fn rate_limit(delay_secs: &mut u64) {
    println!("Colab rate limited the request. Retrying in {delay_secs}s.");
    thread::sleep(Duration::from_secs(*delay_secs));
    *delay_secs = (*delay_secs * 2).min(300);
}

fn sessions(cli: &Path, rate_limit_secs: &mut u64) -> Result<Option<&'static str>, String> {
    loop {
        let output = colab(cli, &["sessions"])?;
        if output.status.success() {
            return active_gpu(&String::from_utf8_lossy(&output.stdout));
        }
        match classify(&output) {
            Failure::Temporary(reason) => println!("Session lookup retry ({reason})"),
            Failure::RateLimited => rate_limit(rate_limit_secs),
            Failure::Fatal(reason) => return Err(format!("Session lookup failed: {reason}")),
            Failure::AcceleratorRejected => return Err("Session lookup rejected".into()),
        }
    }
}

fn claim(cli: &Path) -> Result<&'static str, String> {
    let mut rate_limit_secs = 30;
    let mut candidates = VecDeque::from(GPUS);
    while let Some(gpu) = candidates.pop_front() {
        // Reconcile active assignments before every allocation, including after a timeout.
        if let Some(active) = sessions(cli, &mut rate_limit_secs)? {
            return Ok(active);
        }

        println!("Requesting {gpu} for {SESSION}");
        let output = colab(cli, &["new", "-s", SESSION, "--gpu", gpu])?;
        if output.status.success() {
            for _ in 0..3 {
                if let Some(active) = sessions(cli, &mut rate_limit_secs)? {
                    return Ok(active);
                }
            }
            return Err(format!(
                "Colab accepted {gpu}, but {SESSION} is absent from the session list"
            ));
        }

        match classify(&output) {
            Failure::Temporary(reason) => println!("{gpu} unavailable ({reason})"),
            Failure::RateLimited => rate_limit(&mut rate_limit_secs),
            Failure::AcceleratorRejected => {
                println!("This Colab account cannot request {gpu}");
                continue;
            }
            Failure::Fatal(reason) => return Err(format!("{gpu} allocation failed: {reason}")),
        }
        candidates.push_back(gpu);
    }
    Err("Colab rejected all requested GPU types for this account".into())
}

fn run() -> Result<(), String> {
    let cli = match env::var_os("A1_COLAB_CLI") {
        Some(path) => PathBuf::from(path),
        None => PathBuf::from(env::var_os("HOME").ok_or("HOME is unset")?).join(".local/bin/colab"),
    };
    let lock = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(false)
        .open(env::temp_dir().join("a1-colab-claim.lock"))
        .map_err(|error| format!("Could not open the local allocation lock: {error}"))?;
    lock.try_lock()
        .map_err(|error| format!("Could not obtain the local allocation lock: {error}"))?;

    let gpu = claim(&cli)?;
    println!("READY {SESSION} {gpu}");
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
