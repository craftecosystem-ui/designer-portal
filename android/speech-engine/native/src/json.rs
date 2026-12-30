use crate::recognition::Reply;

pub fn quoted(text: &str, out: &mut String) {
    out.push('"');
    for c in text.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

pub fn reply(reply: &Reply) -> String {
    let mut out = String::from("{\"words\":[");
    for (index, word) in reply.words.iter().enumerate() {
        if index > 0 {
            out.push(',');
        }
        out.push_str("{\"text\":");
        quoted(&word.text, &mut out);
        out.push_str(&format!(",\"start\":{:.2},\"end\":{:.2},\"join\":{}}}", word.start, word.end, word.join));
    }
    out.push(']');
    if let Some(draft) = &reply.draft {
        out.push_str(",\"draft\":");
        quoted(draft, &mut out);
    }
    out.push('}');
    out
}
