mod claim_gpu_common;

use claim_gpu_common::{main_for, Gpu};
use std::process::ExitCode;

fn main() -> ExitCode {
    let group = [
        Gpu::A10040,
        Gpu::A10040,
        Gpu::A10040,
        Gpu::A10080,
        Gpu::A10080,
    ];
    let mut rotation = group.repeat(6);
    rotation.push(Gpu::L4);
    main_for(&rotation)
}
