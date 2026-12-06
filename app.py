import random
import re
from datetime import date

import pandas as pd
import streamlit as st

from src import ai

LEVELS = ["A1", "A2", "B1", "B2", "C1"]
TOPICS = ["À la une", "France", "Monde", "Économie", "Sport", "Culture",
          "Sciences et technologie"]

st.set_page_config(page_title="Actualité du Jour", page_icon="📰", layout="wide")


# ---------- 1) สถานะ ----------
def init_state():
    defaults = {
        "article": None, "nonce": 0, "used_titles": [],
        "adapted": None, "adapted_level": None,
        "vocab": None, "vocab_quiz": None, "vocab_submitted": False,
        "quiz": None, "mcq_submitted": False, "mcq_score": 0,
        "written_results": {},
        # เก็บข้ามข่าวตลอดเซสชัน
        "known": set(),      # คำที่ตอบถูกแล้ว
        "missed": {},        # {คำ: {"detail","count","source"}}
        "score_log": [],     # บันทึกคะแนนทุกกิจกรรม
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def reset_exercises():
    """ล้างแบบฝึกหัดของข่าวเก่า (แต่ไม่ล้างคำที่พลาดและคะแนนสะสม)"""
    st.session_state.vocab = None
    st.session_state.vocab_quiz = None
    st.session_state.vocab_submitted = False
    st.session_state.quiz = None
    st.session_state.mcq_submitted = False
    st.session_state.written_results = {}
    for k in list(st.session_state.keys()):
        if k.startswith(("mcq_", "written_", "vq_")):
            del st.session_state[k]


def add_missed(word: str, detail: str, source: str):
    entry = st.session_state.missed.setdefault(
        word, {"detail": detail, "count": 0, "source": source})
    entry["count"] += 1
    if detail:
        entry["detail"] = detail
    st.session_state.known.discard(word)


def log_score(activity: str, score: float, max_score: float):
    st.session_state.score_log.append({
        "กิจกรรม": activity,
        "ข่าว": st.session_state.article["title"][:40],
        "คะแนน": score,
        "เต็ม": max_score,
    })


def build_vocab_quiz(vocab: list[dict]) -> list[dict]:
    """สร้างข้อสอบ 'คำนี้แปลว่าอะไร' โดยสุ่มตัวลวงจากคำแปลของคำอื่น (ไม่ต้องเรียก AI)"""
    quiz = []
    for v in vocab:
        others = list({o["translation_th"] for o in vocab} - {v["translation_th"]})
        options = random.sample(others, min(3, len(others))) + [v["translation_th"]]
        random.shuffle(options)
        quiz.append({"word": v["word"], "answer": v["translation_th"], "options": options})
    return quiz


def vocab_dataframe(vocab: list[dict], text: str) -> pd.DataFrame:
    """ตารางคำศัพท์ + จำนวนครั้งที่พบในข่าว + สถานะการจำ"""
    rows = []
    low = text.lower()
    for rank, v in enumerate(vocab, start=1):
        w = v["word"]
        if w in st.session_state.known:
            status = "✅ จำได้แล้ว"
        elif w in st.session_state.missed:
            status = "❌ ยังพลาด"
        else:
            status = "⏳ ยังไม่ทดสอบ"
        rows.append({
            "ลำดับสำคัญ": rank,
            "คำศัพท์": w,
            "ชนิดคำ": v["pos"],
            "แปลไทย": v["translation_th"],
            "English": v["translation_en"],
            "พบในข่าว (ครั้ง)": len(re.findall(re.escape(w.lower()), low)),
            "สถานะ": status,
            "ตัวอย่างประโยค": v["example"],
        })
    return pd.DataFrame(rows)


init_state()

# ---------- 2) Sidebar ----------
with st.sidebar:
    st.title("📰 Actualité du Jour !")
    st.caption("ฝึกภาษาฝรั่งเศสด้วยข่าวประจำวัน")
    level = st.select_slider("ระดับภาษา (CEFR)", options=LEVELS, value="B1")
    topic = st.selectbox("หมวดข่าว", TOPICS)
    new_clicked = st.button("🎲 สุ่มข่าวใหม่")
    st.divider()
    log_df = pd.DataFrame(st.session_state.score_log)
    total = int(log_df["คะแนน"].sum()) if not log_df.empty else 0
    st.metric("คะแนนสะสมในเซสชัน", total)
    st.metric("คำที่ยังพลาด", len(st.session_state.missed))
    st.caption("สร้างโดย อนันต์ยศ ห่อทอง รหัสนิสิต 6940258522")

# ---------- 3) ให้ AI ค้นข่าวและเขียนบทความ ----------
if new_clicked or st.session_state.article is None:
    with st.spinner("AI กำลังค้นข่าวล่าสุดและเรียบเรียงบทความ..."):
        try:
            st.session_state.nonce += 1
            article = ai.generate_news(
                topic, date.today().isoformat(),
                tuple(st.session_state.used_titles[-10:]), st.session_state.nonce)
        except Exception as e:
            st.error(f"สร้างข่าวไม่สำเร็จ: {e}")
            st.stop()
    st.session_state.article = article
    st.session_state.used_titles.append(article["title"])
    st.session_state.adapted = None
    reset_exercises()

article = st.session_state.article

# ---------- 4) ปรับระดับภาษา ----------
if st.session_state.adapted is None or st.session_state.adapted_level != level:
    with st.spinner(f"AI กำลังปรับข่าวเป็นระดับ {level}..."):
        st.session_state.adapted = ai.rewrite_article(article["text"], level)
        st.session_state.adapted_level = level
        reset_exercises()

adapted = st.session_state.adapted

# ---------- 5) แท็บ ----------
tab_read, tab_vocab, tab_quiz, tab_progress = st.tabs(
    ["📖 อ่านข่าว", "📚 คำศัพท์", "✍️ แบบฝึกหัด", "📊 ความก้าวหน้า"])

# ===== อ่านข่าว =====
with tab_read:
    st.subheader(article["title"])
    if article["live"]:
        st.caption(f"🌐 เรียบเรียงโดย AI จากข่าวที่ค้นพบเมื่อ {date.today()} · ระดับ {level}")
        if article["sources"]:
            with st.expander("แหล่งข่าวที่ AI ใช้อ้างอิง"):
                for s in article["sources"]:
                    st.markdown(f"- [{s['title']}]({s['url']})")
    else:
        st.warning("⚠️ ค้นข่าวจริงไม่ได้ ข่าวนี้เป็น **ข่าวจำลอง** เพื่อฝึกอ่านเท่านั้น")
    st.write(adapted)

# ===== คำศัพท์ =====
with tab_vocab:
    if st.button("สรุปคำศัพท์จากข่าวนี้"):
        with st.spinner("กำลังสรุปคำศัพท์..."):
            vocab = ai.extract_vocab(adapted, level)
        st.session_state.vocab = vocab
        st.session_state.vocab_quiz = build_vocab_quiz(vocab)
        st.session_state.vocab_submitted = False

    vocab = st.session_state.vocab
    if vocab:
        df = vocab_dataframe(vocab, adapted)
        st.dataframe(df, hide_index=True)
        st.download_button("⬇️ ดาวน์โหลด CSV", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="vocab.csv", mime="text/csv")

        st.markdown("#### ทดสอบคำศัพท์")
        vq = st.session_state.vocab_quiz
        for i, q in enumerate(vq):
            st.radio(f"**{q['word']}** แปลว่า?", q["options"], index=None,
                     key=f"vq_{i}", disabled=st.session_state.vocab_submitted)

        if st.button("ตรวจคำศัพท์", disabled=st.session_state.vocab_submitted):
            by_word = {v["word"]: v for v in vocab}
            correct = 0
            for i, q in enumerate(vq):
                if st.session_state.get(f"vq_{i}") == q["answer"]:
                    correct += 1
                    st.session_state.known.add(q["word"])
                    st.session_state.missed.pop(q["word"], None)
                else:
                    v = by_word[q["word"]]
                    add_missed(q["word"], f"{v['translation_th']} · {v['example']}",
                               "ทดสอบคำศัพท์")
            log_score("คำศัพท์", correct, len(vq))
            st.session_state.vocab_submitted = True
            st.rerun()

        if st.session_state.vocab_submitted:
            st.info("ดูผลได้ในตารางด้านบน (คอลัมน์ 'สถานะ') และแท็บ 'ความก้าวหน้า'")

# ===== แบบฝึกหัด =====
with tab_quiz:
    if st.button("สร้างแบบฝึกหัด"):
        with st.spinner("AI กำลังตั้งคำถาม..."):
            st.session_state.quiz = ai.generate_quiz(adapted, level)
        st.session_state.mcq_submitted = False
        st.session_state.written_results = {}

    quiz = st.session_state.quiz
    if quiz:
        st.markdown("### ส่วนที่ 1: ปรนัย")
        for i, q in enumerate(quiz["mcq"]):
            st.radio(f"{i + 1}. {q['question']}", q["options"], index=None,
                     key=f"mcq_{i}", disabled=st.session_state.mcq_submitted)

        if st.button("ส่งคำตอบปรนัย", disabled=st.session_state.mcq_submitted):
            score = sum(
                1 for i, q in enumerate(quiz["mcq"])
                if st.session_state.get(f"mcq_{i}") == q["options"][q["answer_index"]])
            st.session_state.mcq_score = score
            st.session_state.mcq_submitted = True
            log_score("ปรนัย", score, len(quiz["mcq"]))
            st.rerun()

        if st.session_state.mcq_submitted:
            st.success(f"ได้ {st.session_state.mcq_score} / {len(quiz['mcq'])} คะแนน")
            for i, q in enumerate(quiz["mcq"]):
                correct = q["options"][q["answer_index"]]
                icon = "✅" if st.session_state.get(f"mcq_{i}") == correct else "❌"
                st.markdown(f"{icon} **ข้อ {i + 1}** เฉลย: {correct}  \n{q['explanation']}")

        st.markdown("### ส่วนที่ 2: ข้อเขียน")
        for i, q in enumerate(quiz["written"]):
            st.markdown(f"**{i + 1}. {q['question']}**")
            answer = st.text_area("คำตอบของคุณ (ภาษาฝรั่งเศส)", key=f"written_{i}", height=100)

            if st.button("ตรวจคำตอบ", key=f"grade_{i}"):
                if not answer.strip():
                    st.warning("กรุณาเขียนคำตอบก่อน")
                else:
                    with st.spinner("AI กำลังตรวจ..."):
                        result = ai.grade_written(adapted, q["question"], answer, level)
                    if i not in st.session_state.written_results:   # นับคะแนนครั้งแรกเท่านั้น
                        log_score("ข้อเขียน", float(result["score"]), 10)
                        for item in result.get("vocab_to_review", []):
                            add_missed(item["word"], item["note"], "ข้อเขียน")
                    st.session_state.written_results[i] = result
                    st.rerun()

            res = st.session_state.written_results.get(i)
            if res:
                st.info(f"คะแนน {res['score']}/10 (เนื้อหา {res['comprehension']}/4 · "
                        f"ไวยากรณ์ {res['grammar']}/3 · คำศัพท์ {res['vocabulary']}/3)")
                st.write(res["feedback"])
                st.markdown(f"**แนะนำ:** {res['corrected_answer']}")
                if res.get("vocab_to_review"):
                    st.dataframe(pd.DataFrame(res["vocab_to_review"]).rename(
                        columns={"word": "คำที่ควรทบทวน", "note": "หมายเหตุ"}),
                        hide_index=True)

# ===== ความก้าวหน้า =====
with tab_progress:
    st.markdown("### 📝 คำศัพท์ที่ยังพลาด (สะสมทุกข่าวในเซสชัน)")
    missed = st.session_state.missed
    if missed:
        missed_df = pd.DataFrame([
            {"คำศัพท์": w, "รายละเอียด": d["detail"],
             "พลาดกี่ครั้ง": d["count"], "จากกิจกรรม": d["source"]}
            for w, d in missed.items()
        ]).sort_values("พลาดกี่ครั้ง", ascending=False)
        st.dataframe(missed_df, hide_index=True)
        st.download_button("⬇️ ดาวน์โหลดคำที่พลาด (CSV)",
                           missed_df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="missed_words.csv", mime="text/csv")
    else:
        st.caption("ยังไม่มีคำที่พลาด 🎉")

    st.markdown(f"**คำที่จำได้แล้ว:** {len(st.session_state.known)} คำ")

    st.markdown("### 📈 สรุปคะแนน")
    if st.session_state.score_log:
        log_df = pd.DataFrame(st.session_state.score_log)
        summary = log_df.groupby("กิจกรรม")[["คะแนน", "เต็ม"]].sum()
        summary["เปอร์เซ็นต์"] = (summary["คะแนน"] / summary["เต็ม"] * 100).round(1)
        st.dataframe(summary)
        with st.expander("ประวัติทั้งหมด"):
            st.dataframe(log_df, hide_index=True)
    else:
        st.caption("ยังไม่มีคะแนน ลองทำแบบฝึกหัดดูก่อน")