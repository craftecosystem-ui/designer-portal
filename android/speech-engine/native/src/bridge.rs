use std::collections::BTreeMap;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::atomic::{AtomicI64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard};

use jni_sys::{JNIEnv, jboolean, jbyteArray, jclass, jfloat, jfloatArray, jint, jlong, jsize};
use tinyasr::Models;

use crate::recognition::{Live, Recording, Reply, Settings};
use crate::{cores, json};

struct Held<T>(T);
unsafe impl<T> Send for Held<T> {}
unsafe impl<T> Sync for Held<T> {}

enum Kind {
    Live(Live<'static>),
    Recording(Recording<'static>),
}

struct Open {
    kind: Kind,
    _models: Arc<Held<Models>>,
}

type Shared = Arc<Mutex<Held<Open>>>;

static NEXT: AtomicI64 = AtomicI64::new(1);
static MODELS: Mutex<BTreeMap<i64, Arc<Held<Models>>>> = Mutex::new(BTreeMap::new());
static OPEN: Mutex<BTreeMap<i64, Shared>> = Mutex::new(BTreeMap::new());

const FAILURE_CLASS: &std::ffi::CStr = c"com/craftecosystem/speech/SpeechEngineException";

fn entries<T>(table: &'static Mutex<T>) -> MutexGuard<'static, T> {
    table.lock().unwrap_or_else(|poisoned| poisoned.into_inner())
}

fn fail(env: *mut JNIEnv, message: &str) {
    let plain: String = message.chars().map(|c| if c.is_ascii() && c != '\0' { c } else { '?' }).collect();
    let text = std::ffi::CString::new(plain).unwrap_or_default();
    unsafe {
        let jni = &(**env).v1_1;
        if (jni.ExceptionOccurred)(env).is_null() {
            let class = (jni.FindClass)(env, FAILURE_CLASS.as_ptr());
            if !class.is_null() {
                (jni.ThrowNew)(env, class, text.as_ptr());
            }
        }
    }
}

fn answer<T>(env: *mut JNIEnv, otherwise: T, work: impl FnOnce() -> Result<T, String>) -> T {
    match catch_unwind(AssertUnwindSafe(work)) {
        Ok(Ok(value)) => value,
        Ok(Err(message)) => {
            fail(env, &message);
            otherwise
        }
        Err(_) => {
            fail(env, "The speech engine stopped on an internal error.");
            otherwise
        }
    }
}

fn text(env: *mut JNIEnv, array: jbyteArray) -> Result<String, String> {
    if array.is_null() {
        return Err("A text is missing.".to_string());
    }
    let bytes = unsafe {
        let jni = &(**env).v1_1;
        let length = (jni.GetArrayLength)(env, array);
        let mut bytes = vec![0i8; length.max(0) as usize];
        (jni.GetByteArrayRegion)(env, array, 0, length, bytes.as_mut_ptr());
        bytes.into_iter().map(|b| b as u8).collect::<Vec<u8>>()
    };
    String::from_utf8(bytes).map_err(|_| "A text is not UTF-8.".to_string())
}

fn sound(env: *mut JNIEnv, array: jfloatArray, count: jint) -> Result<Vec<f32>, String> {
    if array.is_null() {
        return Err("The sound is missing.".to_string());
    }
    unsafe {
        let jni = &(**env).v1_1;
        let length = (jni.GetArrayLength)(env, array);
        if count < 0 || count > length {
            return Err("The sound is shorter than the count given.".to_string());
        }
        let mut pcm = vec![0f32; count as usize];
        (jni.GetFloatArrayRegion)(env, array, 0, count, pcm.as_mut_ptr());
        for sample in &mut pcm {
            *sample = sample.clamp(-1.0, 1.0);
        }
        Ok(pcm)
    }
}

fn bytes(env: *mut JNIEnv, value: &str) -> Result<jbyteArray, String> {
    unsafe {
        let jni = &(**env).v1_1;
        let array = (jni.NewByteArray)(env, value.len() as jsize);
        if array.is_null() {
            return Err("There is no memory for the text.".to_string());
        }
        (jni.SetByteArrayRegion)(env, array, 0, value.len() as jsize, value.as_ptr().cast());
        Ok(array)
    }
}

fn models(handle: jlong) -> Result<Arc<Held<Models>>, String> {
    entries(&MODELS).get(&handle).cloned().ok_or_else(|| "The speech model is not loaded.".to_string())
}

fn with_open<T>(handle: jlong, work: impl FnOnce(&mut Kind) -> Result<T, String>) -> Result<T, String> {
    let shared = entries(&OPEN).get(&handle).cloned().ok_or("This recognition is closed.")?;
    let mut open = shared.lock().map_err(|_| "This recognition stopped on an internal error.")?;
    work(&mut open.0.kind)
}

fn replied(env: *mut JNIEnv, reply: &Reply) -> Result<jbyteArray, String> {
    bytes(env, &json::reply(reply))
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_loadModel(
    env: *mut JNIEnv,
    _class: jclass,
    model_path: jbyteArray,
    vad_path: jbyteArray,
    threads: jint,
) -> jlong {
    answer(env, 0, || {
        let (model_path, vad_path) = (text(env, model_path)?, text(env, vad_path)?);
        let mut loaded = Models::load_file(&model_path, &vad_path).map_err(str::to_string)?;
        let wanted = if threads > 0 { threads as usize } else { cores::pin_to_large_cores().max(1) };
        loaded.set_threads(wanted.min(8));
        let handle = NEXT.fetch_add(1, Ordering::Relaxed);
        entries(&MODELS).insert(handle, Arc::new(Held(loaded)));
        Ok(handle)
    })
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_languages(
    env: *mut JNIEnv,
    _class: jclass,
    model: jlong,
) -> jbyteArray {
    answer(env, std::ptr::null_mut(), || bytes(env, &models(model)?.0.langs().join("\n")))
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_freeModel(env: *mut JNIEnv, _class: jclass, model: jlong) {
    answer(env, (), || {
        let freed = entries(&MODELS).remove(&model);
        drop(freed);
        Ok(())
    })
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_open(
    env: *mut JNIEnv,
    _class: jclass,
    model: jlong,
    language: jbyteArray,
    live: jboolean,
    beam: jint,
    low_cpu: jboolean,
    phrases: jbyteArray,
    phrase_score: jfloat,
) -> jlong {
    answer(env, 0, || {
        let held = models(model)?;
        let mut settings = Settings::new(&text(env, language)?);
        settings.beam = beam.clamp(1, 16) as usize;
        settings.low_cpu = low_cpu;
        settings.phrases = text(env, phrases)?.lines().map(str::to_string).collect();
        settings.phrase_score = if phrase_score.is_finite() { phrase_score } else { 0.0 };
        let lent: &'static Models = unsafe { &*(&held.0 as *const Models) };
        let kind = if live { Kind::Live(Live::new(lent, settings)?) } else { Kind::Recording(Recording::new(lent, settings)?) };
        let handle = NEXT.fetch_add(1, Ordering::Relaxed);
        entries(&OPEN).insert(handle, Arc::new(Mutex::new(Held(Open { kind, _models: held }))));
        Ok(handle)
    })
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_push(
    env: *mut JNIEnv,
    _class: jclass,
    recognition: jlong,
    pcm: jfloatArray,
    count: jint,
) -> jbyteArray {
    answer(env, std::ptr::null_mut(), || {
        let pcm = sound(env, pcm, count)?;
        let reply = with_open(recognition, |kind| match kind {
            Kind::Live(live) => live.push(&pcm),
            Kind::Recording(recording) => recording.push(&pcm).map(|()| Reply::default()),
        })?;
        replied(env, &reply)
    })
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_finish(
    env: *mut JNIEnv,
    _class: jclass,
    recognition: jlong,
) -> jbyteArray {
    answer(env, std::ptr::null_mut(), || {
        let reply = with_open(recognition, |kind| match kind {
            Kind::Live(live) => live.finish(),
            Kind::Recording(recording) => {
                recording.finish();
                Ok(Reply::default())
            }
        })?;
        replied(env, &reply)
    })
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_next(
    env: *mut JNIEnv,
    _class: jclass,
    recognition: jlong,
) -> jbyteArray {
    answer(env, std::ptr::null_mut(), || {
        let next = with_open(recognition, |kind| match kind {
            Kind::Live(_) => Ok(None),
            Kind::Recording(recording) => Ok(recording.next()),
        })?;
        next.map_or(Ok(std::ptr::null_mut()), |reply| replied(env, &reply))
    })
}

#[unsafe(no_mangle)]
pub extern "system" fn Java_com_craftecosystem_speech_SpeechNative_close(env: *mut JNIEnv, _class: jclass, recognition: jlong) {
    answer(env, (), || {
        let closed = entries(&OPEN).remove(&recognition);
        drop(closed);
        Ok(())
    })
}
