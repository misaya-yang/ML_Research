mod claim_gpu_common;

use claim_gpu_common::{main_for, Gpu};
use std::process::ExitCode;

fn main() -> ExitCode {
    let mut rotation = vec![Gpu::G4; 5];
    rotation.push(Gpu::H100);
    main_for(&rotation)
}
