use std::cell::Cell;
use std::time::Instant;

use tinyasr::{Event, Models, Options, SAMPLE_RATE, Session, Transcription, Word};

const STEP: usize = SAMPLE_RATE as usize / 10;
const SENTENCE_ENDS: [char; 3] = ['।', '॥', '۔'];

#[derive(Clone, Debug)]
pub struct Settings {
    pub language: String,
    pub beam: usize,
    pub low_cpu: bool,
    pub longest_open_seconds: f64,
    pub clock_step_seconds: f64,
    pub clock_rate: f64,
    pub lead_in_seconds: f64,
    pub phrases: Vec<String>,
    pub phrase_score: f32,
}

impl Settings {
    pub fn new(language: &str) -> Settings {
        Settings {
            language: language.to_string(),
            beam: tinyasr::DEFAULT_BEAM,
            low_cpu: true,
            longest_open_seconds: 40.0,
            clock_step_seconds: 1.0,
            clock_rate: 1.0,
            lead_in_seconds: 0.5,
            phrases: Vec::new(),
            phrase_score: 0.0,
        }
    }

    fn phrase_list(&self) -> Vec<&str> {
        self.phrases.iter().map(|p| p.trim()).filter(|p| !p.is_empty()).collect()
    }
}

#[derive(Default, Debug)]
pub struct Reply {
    pub words: Vec<Word>,
    pub draft: Option<String>,
}

pub fn joined(words: &[Word]) -> String {
    let mut out = String::new();
    for word in words {
        if !out.is_empty() && !word.join {
            out.push(' ');
        }
        out.push_str(&word.text);
    }
    out
}

fn without_second_stop(text: String) -> String {
    let bare = text.trim_end_matches('.');
    if bare.len() < text.len() && bare.ends_with(SENTENCE_ENDS) { bare.to_string() } else { text }
}

fn placed(words: Vec<Word>, shift: f64) -> impl Iterator<Item = Word> {
    words.into_iter().map(move |word| Word {
        text: without_second_stop(word.text),
        start: (word.start as f64 + shift).max(0.0) as f32,
        end: (word.end as f64 + shift).max(0.0) as f32,
        join: word.join,
    })
}

fn checked(pcm: &[f32]) -> Result<(), String> {
    if pcm.iter().all(|sample| sample.is_finite()) {
        Ok(())
    } else {
        Err("The sound holds a sample that is not a number.".to_string())
    }
}

fn clock(settings: &Settings) -> Box<dyn Fn() -> f64> {
    let (step, rate) = (settings.clock_step_seconds, settings.clock_rate);
    let last = Cell::new(Instant::now());
    let shown = Cell::new(0.0f64);
    Box::new(move || {
        let now = Instant::now();
        let passed = now.duration_since(last.replace(now)).as_secs_f64() * rate;
        shown.set(shown.get() + if step > 0.0 { passed.min(step) } else { passed });
        shown.get()
    })
}

pub struct Live<'m> {
    models: &'m Models,
    settings: Settings,
    session: Option<Session<'m>>,
    begun_at: u64,
    heard: u64,
    settled_at: u64,
    pub restarts: u32,
}

impl<'m> Live<'m> {
    pub fn new(models: &'m Models, settings: Settings) -> Result<Live<'m>, String> {
        let session = Self::open(models, &settings)?;
        Ok(Live { models, settings, session: Some(session), begun_at: 0, heard: 0, settled_at: 0, restarts: 0 })
    }

    fn open(models: &'m Models, settings: &Settings) -> Result<Session<'m>, String> {
        let options = Options {
            clock: Some(clock(settings)),
            beam: settings.beam.max(1),
            low_cpu: settings.low_cpu,
            ..Options::default()
        };
        let mut session = Session::new(models, &settings.language, options)?;
        session.set_context_phrases(&settings.phrase_list(), settings.phrase_score);
        Ok(session)
    }

    fn take(&mut self, events: Vec<Event>, reply: &mut Reply) {
        let shift = self.begun_at as f64 / SAMPLE_RATE as f64;
        for event in events {
            match event {
                Event::Commit(words) => {
                    self.settled_at = self.heard;
                    reply.words.extend(placed(words, shift));
                }
                Event::Partial { open, tail } => {
                    let words: Vec<Word> = placed(open, shift).chain(placed(tail, shift)).collect();
                    reply.draft = Some(joined(&words));
                }
                Event::Replace(_) | Event::Eou { .. } => {}
            }
        }
    }

    pub fn push(&mut self, pcm: &[f32]) -> Result<Reply, String> {
        checked(pcm)?;
        let mut reply = Reply::default();
        for part in pcm.chunks(STEP) {
            let session = self.session.as_mut().ok_or("This recognition has already ended.")?;
            let events = session.push(part);
            self.heard += part.len() as u64;
            self.take(events, &mut reply);
            let open = (self.heard - self.settled_at) as f64 / SAMPLE_RATE as f64;
            if self.settings.longest_open_seconds > 0.0 && open >= self.settings.longest_open_seconds {
                self.restart(&mut reply)?;
            }
        }
        Ok(reply)
    }

    fn restart(&mut self, reply: &mut Reply) -> Result<(), String> {
        if let Some(mut session) = self.session.take() {
            let events = session.finish();
            self.take(events, reply);
        }
        reply.draft = Some(String::new());
        self.begun_at = self.heard;
        self.settled_at = self.heard;
        self.restarts += 1;
        self.session = Some(Self::open(self.models, &self.settings)?);
        Ok(())
    }

    pub fn finish(&mut self) -> Result<Reply, String> {
        let mut session = self.session.take().ok_or("This recognition has already ended.")?;
        let events = session.finish();
        let mut reply = Reply::default();
        self.take(events, &mut reply);
        reply.draft = Some(String::new());
        Ok(reply)
    }
}

pub struct Recording<'m> {
    transcription: Transcription<'m>,
    lead_in: f64,
    ended: bool,
}

impl<'m> Recording<'m> {
    pub fn new(models: &'m Models, settings: Settings) -> Result<Recording<'m>, String> {
        let mut transcription = Transcription::new(models, &settings.language, settings.beam)?;
        transcription.set_context_phrases(&settings.phrase_list(), settings.phrase_score);
        let quiet = (settings.lead_in_seconds.max(0.0) * SAMPLE_RATE as f64) as usize;
        transcription.push(&vec![0.0; quiet]);
        Ok(Recording { transcription, lead_in: quiet as f64 / SAMPLE_RATE as f64, ended: false })
    }

    pub fn push(&mut self, pcm: &[f32]) -> Result<(), String> {
        checked(pcm)?;
        if self.ended {
            return Err("This recognition has already ended.".to_string());
        }
        self.transcription.push(pcm);
        Ok(())
    }

    pub fn finish(&mut self) {
        self.ended = true;
        self.transcription.finish();
    }

    pub fn next(&mut self) -> Option<Reply> {
        let words = self.transcription.next()?;
        Some(Reply { words: placed(words, -self.lead_in).collect(), draft: None })
    }
}
