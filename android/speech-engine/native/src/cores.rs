unsafe extern "C" {
    fn sched_setaffinity(pid: i32, size: usize, mask: *const u64) -> i32;
}

const MOST_THREADS: usize = 4;

fn capacities() -> Vec<u32> {
    (0..64)
        .map_while(|core| std::fs::read_to_string(format!("/sys/devices/system/cpu/cpu{core}/cpu_capacity")).ok())
        .map(|text| text.trim().parse().unwrap_or(0))
        .collect()
}

pub fn pin_to_large_cores() -> usize {
    let capacities = capacities();
    let largest = capacities.iter().copied().max().unwrap_or(0);
    if largest == 0 {
        return 0;
    }
    let mut mask = 0u64;
    let mut count = 0;
    for (core, capacity) in capacities.iter().enumerate() {
        if capacity * 10 >= largest * 9 {
            mask |= 1 << core;
            count += 1;
        }
    }
    let pinned = unsafe { sched_setaffinity(0, size_of::<u64>(), &mask) } == 0;
    if pinned { count.min(MOST_THREADS) } else { 0 }
}
