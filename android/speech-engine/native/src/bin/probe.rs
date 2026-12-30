use std::time::{Duration, Instant};

use craft_speech::json;
use craft_speech::recognition::{Live, Recording, Reply, Settings, joined};
use tinyasr::{Models, SAMPLE_RATE, Word};

#[repr(C)]
struct Moment {
    seconds: std::ffi::c_long,
    nanoseconds: std::ffi::c_long,
}

unsafe extern "C" {
    fn clock_gettime(clock: i32, at: *mut Moment) -> i32;
}

const PROCESS_CPU: i32 = 2;

fn cpu_seconds() -> f64 {
    let mut at = Moment { seconds: 0, nanoseconds: 0 };
    unsafe { clock_gettime(PROCESS_CPU, &mut at) };
    at.seconds as f64 + at.nanoseconds as f64 / 1e9
}

fn status_kib(field: &str) -> u64 {
    std::fs::read_to_string("/proc/self/status")
        .unwrap_or_default()
        .lines()
        .find_map(|line| line.strip_prefix(field)?.strip_prefix(':')?.split_whitespace().next()?.parse().ok())
        .unwrap_or(0)
}

fn wav(path: &str) -> Vec<f32> {
    let bytes = std::fs::read(path).unwrap_or_else(|error| panic!("{path}: {error}"));
    assert!(bytes.len() > 44 && &bytes[..4] == b"RIFF", "{path} is not a WAV file");
    let mut at = 12;
    while at + 8 <= bytes.len() {
        let size = u32::from_le_bytes(bytes[at + 4..at + 8].try_into().unwrap()) as usize;
        if &bytes[at..at + 4] == b"data" {
            let end = (at + 8 + size).min(bytes.len());
            return bytes[at + 8..end].chunks_exact(2).map(|b| i16::from_le_bytes([b[0], b[1]]) as f32 / 32768.0).collect();
        }
        at += 8 + size + size % 2;
    }
    panic!("{path} has no sound in it");
}

struct Request {
    model: String,
    vad: String,
    mode: String,
    threads: usize,
    block: usize,
    paced: bool,
    drain_each: bool,
    repeat: usize,
    buzz: usize,
    name: String,
    settings: Settings,
    clips: Vec<String>,
}

fn request() -> Request {
    let mut r = Request {
        model: String::new(),
        vad: String::new(),
        mode: "file".to_string(),
        threads: 1,
        block: 100,
        paced: false,
        drain_each: false,
        repeat: 1,
        buzz: 0,
        name: String::new(),
        settings: Settings::new("hi"),
        clips: Vec::new(),
    };
    let mut args = std::env::args().skip(1);
    while let Some(arg) = args.next() {
        if !arg.starts_with("--") {
            r.clips.push(arg);
            continue;
        }
        let value = args.next().unwrap_or_else(|| panic!("{arg} needs a value"));
        let number = || value.parse::<f64>().unwrap_or_else(|_| panic!("{arg} needs a number"));
        match arg.as_str() {
            "--model" => r.model = value,
            "--vad" => r.vad = value,
            "--mode" => r.mode = value,
            "--name" => r.name = value,
            "--language" => r.settings.language = value,
            "--threads" => r.threads = number() as usize,
            "--block-ms" => r.block = number() as usize,
            "--paced" => r.paced = number() != 0.0,
            "--drain-each" => r.drain_each = number() != 0.0,
            "--repeat" => r.repeat = number() as usize,
            "--buzz-seconds" => r.buzz = number() as usize,
            "--beam" => r.settings.beam = number() as usize,
            "--low-cpu" => r.settings.low_cpu = number() != 0.0,
            "--longest-open" => r.settings.longest_open_seconds = number(),
            "--clock-step" => r.settings.clock_step_seconds = number(),
            "--clock-rate" => r.settings.clock_rate = number(),
            "--lead-in" => r.settings.lead_in_seconds = number(),
            "--phrases" => r.settings.phrases = value.split(',').map(str::to_string).collect(),
            _ => panic!("{arg} is not known"),
        }
    }
    r
}

fn buzz(pcm: &[f32], seconds: usize) -> Vec<f32> {
    let piece = SAMPLE_RATE as usize * 60 / 1000;
    let loudest = (0..pcm.len().saturating_sub(piece))
        .step_by(piece)
        .max_by(|a, b| {
            let power = |at: usize| pcm[at..at + piece].iter().map(|s| s * s).sum::<f32>();
            power(*a).total_cmp(&power(*b))
        })
        .unwrap_or(0);
    pcm[loudest..loudest + piece].iter().copied().cycle().take(seconds * SAMPLE_RATE as usize).collect()
}

#[derive(Default)]
struct Outcome {
    words: Vec<Word>,
    first_text: Option<f64>,
    first_words: Option<f64>,
    longest_step: f64,
    finish: f64,
    restarts: u32,
}

fn run(models: &Models, r: &Request, pcm: &[f32]) -> Result<Outcome, String> {
    let block = SAMPLE_RATE as usize * r.block / 1000;
    let begun = Instant::now();
    let mut out = Outcome::default();
    let note = |reply: Reply, out: &mut Outcome| {
        if out.first_text.is_none() && (reply.draft.as_ref().is_some_and(|d| !d.is_empty()) || !reply.words.is_empty()) {
            out.first_text = Some(begun.elapsed().as_secs_f64());
        }
        if out.first_words.is_none() && !reply.words.is_empty() {
            out.first_words = Some(begun.elapsed().as_secs_f64());
        }
        out.words.extend(reply.words);
    };
    if r.mode == "live" {
        let mut live = Live::new(models, r.settings.clone())?;
        for (index, part) in pcm.chunks(block).enumerate() {
            if r.paced {
                let due = Duration::from_secs_f64((index * block + part.len()) as f64 / SAMPLE_RATE as f64);
                std::thread::sleep(due.saturating_sub(begun.elapsed()));
            }
            let step = Instant::now();
            let reply = live.push(part)?;
            out.longest_step = out.longest_step.max(step.elapsed().as_secs_f64());
            note(reply, &mut out);
        }
        let ending = Instant::now();
        let reply = live.finish()?;
        out.finish = ending.elapsed().as_secs_f64();
        out.restarts = live.restarts;
        note(reply, &mut out);
    } else {
        let mut recording = Recording::new(models, r.settings.clone())?;
        for part in pcm.chunks(block) {
            recording.push(part)?;
            while r.drain_each {
                let Some(reply) = recording.next() else { break };
                note(reply, &mut out);
            }
        }
        recording.finish();
        while let Some(reply) = recording.next() {
            note(reply, &mut out);
        }
    }
    Ok(out)
}

fn seconds(value: Option<f64>) -> String {
    value.map_or("null".to_string(), |v| format!("{v:.2}"))
}

fn main() {
    let r = request();
    let begun = Instant::now();
    let mut models = Models::load_file(&r.model, &r.vad).unwrap_or_else(|error| panic!("{}: {error}", r.model));
    models.set_threads(r.threads);
    let load = begun.elapsed().as_secs_f64();
    println!(
        "{{\"run\":\"{}\",\"mode\":\"{}\",\"languages\":\"{}\",\"language\":\"{}\",\"threads\":{},\"beam\":{},\"lowCpu\":{},\"blockMs\":{},\"paced\":{},\"drainEach\":{},\"longestOpen\":{},\"clockStep\":{},\"clockRate\":{},\"leadIn\":{},\"loadSeconds\":{load:.2},\"rssAfterLoadKiB\":{}}}",
        r.name, r.mode, models.langs().join(" "), r.settings.language, r.threads, r.settings.beam, r.settings.low_cpu, r.block, r.paced,
        r.drain_each, r.settings.longest_open_seconds, r.settings.clock_step_seconds, r.settings.clock_rate, r.settings.lead_in_seconds, status_kib("VmRSS")
    );
    for clip in &r.clips {
        let mut pcm = wav(clip).repeat(r.repeat);
        if r.buzz > 0 {
            pcm = buzz(&pcm, r.buzz);
        }
        let audio = pcm.len() as f64 / SAMPLE_RATE as f64;
        let (wall, cpu) = (Instant::now(), cpu_seconds());
        let out = run(&models, &r, &pcm).unwrap_or_else(|error| panic!("{clip}: {error}"));
        let (wall, cpu) = (wall.elapsed().as_secs_f64(), cpu_seconds() - cpu);
        let mut text = String::new();
        json::quoted(&joined(&out.words), &mut text);
        println!(
            "{{\"run\":\"{}\",\"clip\":\"{}\",\"audio\":{audio:.2},\"wall\":{wall:.2},\"cpu\":{cpu:.2},\"cpuPerAudio\":{:.3},\"wallPerAudio\":{:.3},\"firstText\":{},\"firstFinal\":{},\"longestStep\":{:.3},\"finish\":{:.3},\"restarts\":{},\"words\":{},\"peakKiB\":{},\"text\":{text}}}",
            r.name, clip.rsplit('/').next().unwrap_or(clip), cpu / audio, wall / audio, seconds(out.first_text), seconds(out.first_words),
            out.longest_step, out.finish, out.restarts, out.words.len(), status_kib("VmHWM")
        );
    }
}
