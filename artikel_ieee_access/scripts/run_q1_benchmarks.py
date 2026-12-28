#!/usr/bin/env python3
"""
Reproducible Q1 Benchmark Suite for Lontar v4.2 (IEEE Access).
Runs:
  Exp 1: Head-to-head Startup Latency (n=30) & Idle RSS Memory (Lontar Rust vs Node.js vs Python).
  Exp 2: Grounded Retrieval Quality (P@1, P@4, R@4, MRR, NDCG@4, latency) across chunk sizes
         comparing Pure Lexical (Eq. 3), SQLite FTS5 BM25, and Hybrid FTS5+Lexical on 20 real files / 30 queries.
"""
import glob
import json
import math
import os
import re
import sqlite3
import statistics
import subprocess
import time

ROOT = "/Users/zakky/Documents/Zakky/Proyek 2 Lontar/crootagent-dev"
LONTAR_BIN = "/Users/zakky/.local/bin/lontar"
OUT_JSON = os.path.join(ROOT, "laporan/artikel_ieee_access/scripts/q1_exp12_results.json")


def bench_startup(cmd, n=30):
    # Warmup 2 runs
    for _ in range(2):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    samples = []
    for _ in range(n):
        t0 = time.perf_counter()
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        samples.append((time.perf_counter() - t0) * 1000.0)
    samples_sorted = sorted(samples)
    p95 = samples_sorted[int(0.95 * (n - 1))]
    return {
        "n": n,
        "mean_ms": round(statistics.mean(samples), 2),
        "std_ms": round(statistics.stdev(samples), 2),
        "median_ms": round(statistics.median(samples), 2),
        "p95_ms": round(p95, 2),
        "min_ms": round(min(samples), 2),
        "max_ms": round(max(samples), 2),
    }


def measure_idle_rss_mb(cmd, wait_sec=0.8, trials=5):
    rss_list = []
    for _ in range(trials):
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            time.sleep(wait_sec)
            out = subprocess.check_output(["ps", "-o", "rss=", "-p", str(proc.pid)], text=True).strip()
            if out:
                rss_list.append(int(out) / 1024.0)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
    return {
        "trials": len(rss_list),
        "mean_mb": round(statistics.mean(rss_list), 2),
        "std_mb": round(statistics.stdev(rss_list), 2) if len(rss_list) > 1 else 0.0,
        "min_mb": round(min(rss_list), 2),
        "max_mb": round(max(rss_list), 2),
    }


def run_exp1():
    print("[Exp 1] Running head-to-head runtime startup (n=30) & idle RSS (n=5)...")
    lontar_bin_mb = round(os.path.getsize(LONTAR_BIN) / (1024.0 * 1024.0), 2)
    return {
        "lontar_binary_mb": lontar_bin_mb,
        "startup": {
            "lontar_rust": bench_startup([LONTAR_BIN, "--version"], 30),
            "python3_bare": bench_startup(["python3", "-c", "print('ok')"], 30),
            "node_bare": bench_startup(["node", "-e", "console.log('ok')"], 30),
            "npx_wrapper": bench_startup(["npx", "--version"], 30),
        },
        "idle_rss": {
            "lontar_rust": measure_idle_rss_mb([LONTAR_BIN, "chat", "--classic"], 0.8, 5),
            "python3_repl": measure_idle_rss_mb(["python3", "-i"], 0.8, 5),
            "node_repl": measure_idle_rss_mb(["node", "-i"], 0.8, 5),
        },
    }


def chunk_words(text, w_c=800, w_o=100):
    words = text.split()
    if not words or w_c <= 0:
        return []
    if len(words) <= w_c:
        return [" ".join(words)]
    step = max(1, w_c - w_o)
    chunks = []
    start = 0
    while start < len(words):
        end = min(len(words), start + w_c)
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start += step
    return chunks


def tokenize_query(q):
    tokens = []
    for raw in re.split(r"[^a-zA-Z0-9_]+", q.lower()):
        if len(raw) > 2:
            tokens.append(raw)
    return list(dict.fromkeys(tokens))


def lexical_score(chunk_text, terms):
    low = chunk_text.lower()
    score = 0
    for t in terms:
        cnt = low.count(t)
        if cnt > 0:
            score += 2 + min(cnt, 3)
    return score


def run_exp2():
    print("[Exp 2] Running retrieval quality & latency benchmark on 20 real corpus files / 30 queries...")
    corpus_specs = [
        ("db.rs", os.path.join(ROOT, "crootagent/src/db.rs")),
        ("router.rs", os.path.join(ROOT, "crootagent/src/router.rs")),
        ("sync.rs", os.path.join(ROOT, "crootagent/src/sync.rs")),
        ("session.rs", os.path.join(ROOT, "crootagent/src/session.rs")),
        ("config.rs", os.path.join(ROOT, "crootagent/src/config.rs")),
        ("mcp.rs", os.path.join(ROOT, "crootagent/src/mcp.rs")),
        ("media.rs", os.path.join(ROOT, "crootagent/src/media.rs")),
        ("diff.rs", os.path.join(ROOT, "crootagent/src/diff.rs")),
        ("document_mod.rs", os.path.join(ROOT, "crootagent/src/document/mod.rs")),
        ("document_archive.rs", os.path.join(ROOT, "crootagent/src/document/archive.rs")),
        ("agent_context.rs", os.path.join(ROOT, "crootagent/src/agent/context.rs")),
        ("tui_notify.rs", os.path.join(ROOT, "crootagent/src/tui/notify.rs")),
        ("read_file.rs", os.path.join(ROOT, "crootagent/src/tools/read_file.rs")),
        ("write_file.rs", os.path.join(ROOT, "crootagent/src/tools/write_file.rs")),
        ("doctor.rs", os.path.join(ROOT, "crootagent/src/commands/doctor.rs")),
        ("syncBundle.js", os.path.join(ROOT, "lontar/src/core/syncBundle.js")),
        ("contextBudget.js", os.path.join(ROOT, "lontar/src/core/contextBudget.js")),
        ("archiveExtractors.js", os.path.join(ROOT, "lontar/src/core/archiveExtractors.js")),
        ("bab2.tex", os.path.join(ROOT, "laporan/chapters/bab2.tex")),
        ("bab3.tex", os.path.join(ROOT, "laporan/chapters/bab3.tex")),
    ]

    docs = {}
    total_words = 0
    for name, path in corpus_specs:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        docs[name] = txt
        total_words += len(txt.split())

    # 30 ground-truth technical queries mapped to authoritative target doc(s)
    queries = [
        ("PRAGMA foreign_keys ensure_session SQLite schema migration", {"db.rs"}),
        ("FTS5 BM25 document_chunks_fts virtual table search", {"db.rs"}),
        ("token_usage_logs prompt_tokens completion_tokens tracking", {"db.rs"}),
        ("HealthRegistry QuotaExhausted HTTP 429 failover candidate", {"router.rs"}),
        ("classify_health_error Unavailable AuthError NetworkError", {"router.rs"}),
        ("PBKDF2 HMAC SHA256 210000 iterations AES-256-GCM", {"sync.rs", "syncBundle.js"}),
        ("lontar1z deflate-raw QR code AAD lontar-sync-v1z", {"sync.rs", "syncBundle.js"}),
        ("SessionStore new_draft lazy persistence empty session cleanup", {"session.rs"}),
        ("effective_context_window learned context limit 32k config", {"config.rs"}),
        ("Model Context Protocol stdio JSON-RPC tool discovery", {"mcp.rs"}),
        ("ffmpeg ffprobe video frame extraction audio metadata", {"media.rs"}),
        ("unified diff line changes similar crate HITL preview", {"diff.rs"}),
        ("SHA-256 document chunking overlap word window", {"document_mod.rs"}),
        ("PPTX slide XML XLSX sharedStrings EPUB container archive", {"document_archive.rs", "archiveExtractors.js"}),
        ("ZIP path traversal secret file .env pem key guardrail", {"document_archive.rs", "archiveExtractors.js"}),
        ("RAR bsdtar unrar stdout pipe extraction", {"document_archive.rs"}),
        ("context_length_exceeded overflow recovery prune tool outputs", {"agent_context.rs", "contextBudget.js"}),
        ("emergency_trim_messages rolling summary compaction", {"agent_context.rs", "contextBudget.js"}),
        ("pentatonic bell chime WAV synthesis 587 Hz 880 Hz 1174 Hz", {"tui_notify.rs"}),
        ("ReadFileTool docx pdf pptx xlsx epub zip delegate", {"read_file.rs"}),
        ("WriteFileTool atomic rename temporary file lonta_tmp", {"write_file.rs"}),
        ("lontar doctor update HTTP HEAD releases latest 403", {"doctor.rs"}),
        ("WebCrypto SubtleCrypto CompressionStream deflate-raw browser", {"syncBundle.js"}),
        ("buildRollingHistorySummary estimateTokens context budget", {"contextBudget.js"}),
        ("readZipCentralDirectory inflateRawBytes browser archive", {"archiveExtractors.js"}),
        ("ReAct reasoning acting toolformer SWE-agent literature", {"bab2.tex"}),
        ("FrugalGPT RouteLLM cost aware multi-LLM routing", {"bab2.tex"}),
        ("Entity Relationship Diagram ERD six tables SQLite architecture", {"bab3.tex"}),
        ("Human-in-the-Loop permission levels RequestReview Turbo", {"bab3.tex", "config.rs"}),
        ("PBKDF2 brute force work factor 6-digit PIN security", {"bab2.tex", "bab3.tex"}),
    ]

    configs = [
        {"w_c": 400, "w_o": 100},
        {"w_c": 600, "w_o": 100},
        {"w_c": 800, "w_o": 100},
        {"w_c": 1000, "w_o": 100},
    ]

    results = []
    for cfg in configs:
        w_c, w_o = cfg["w_c"], cfg["w_o"]
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE chunks (id INTEGER PRIMARY KEY, doc TEXT, content TEXT)")
        conn.execute("CREATE VIRTUAL TABLE chunks_fts USING fts5(content, content='chunks', content_rowid='id')")

        all_chunks = []
        cid = 1
        t_idx0 = time.perf_counter()
        for doc_name, txt in docs.items():
            for ch in chunk_words(txt, w_c, w_o):
                conn.execute("INSERT INTO chunks (id, doc, content) VALUES (?, ?, ?)", (cid, doc_name, ch))
                conn.execute("INSERT INTO chunks_fts (rowid, content) VALUES (?, ?)", (cid, ch))
                all_chunks.append((cid, doc_name, ch))
                cid += 1
        conn.commit()
        idx_ms = (time.perf_counter() - t_idx0) * 1000.0

        def eval_mode(mode):
            p1_list, p4_list, r4_list, mrr_list, ndcg4_list, lat_list = [], [], [], [], [], []
            for q_text, gold_docs in queries:
                terms = tokenize_query(q_text)
                t0 = time.perf_counter()
                if mode == "lexical":
                    scored = []
                    for _, dname, ch in all_chunks:
                        sc = lexical_score(ch, terms)
                        if sc > 0:
                            scored.append((sc, dname))
                    scored.sort(key=lambda x: x[0], reverse=True)
                    top_docs = [d for _, d in scored[:4]]
                elif mode == "fts5_bm25":
                    fts_q = " OR ".join(f'"{t}"' for t in terms)
                    rows = conn.execute(
                        "SELECT c.doc, bm25(chunks_fts) AS sc FROM chunks_fts "
                        "JOIN chunks c ON c.id = chunks_fts.rowid "
                        "WHERE chunks_fts MATCH ? ORDER BY sc LIMIT 4",
                        (fts_q,),
                    ).fetchall()
                    top_docs = [r[0] for r in rows]
                else:  # hybrid (FTS5 BM25 primary + Lexical Eq.3 tiebreak/fallback)
                    fts_q = " OR ".join(f'"{t}"' for t in terms)
                    rows = conn.execute(
                        "SELECT c.doc, c.content, bm25(chunks_fts) AS sc FROM chunks_fts "
                        "JOIN chunks c ON c.id = chunks_fts.rowid "
                        "WHERE chunks_fts MATCH ? ORDER BY sc LIMIT 12",
                        (fts_q,),
                    ).fetchall()
                    if rows:
                        # Combine normalized BM25 rank + lexical breadth score
                        reranked = []
                        for rank_idx, (dname, ch, bm) in enumerate(rows):
                            lex = lexical_score(ch, terms)
                            comb = (-bm) + 0.35 * lex
                            reranked.append((comb, dname))
                        reranked.sort(key=lambda x: x[0], reverse=True)
                        top_docs = [d for _, d in reranked[:4]]
                    else:
                        scored = [(lexical_score(ch, terms), dname) for _, dname, ch in all_chunks]
                        scored.sort(key=lambda x: x[0], reverse=True)
                        top_docs = [d for sc, d in scored[:4] if sc > 0]
                lat_ms = (time.perf_counter() - t0) * 1000.0
                lat_list.append(lat_ms)

                # Metrics
                hits = [1 if d in gold_docs else 0 for d in top_docs]
                p1_list.append(hits[0] if hits else 0.0)
                p4_list.append(sum(hits) / 4.0)
                matched_gold = len(set(top_docs) & gold_docs)
                r4_list.append(matched_gold / len(gold_docs))
                rr = 0.0
                for idx, h in enumerate(hits, start=1):
                    if h:
                        rr = 1.0 / idx
                        break
                mrr_list.append(rr)
                dcg = sum(h / math.log2(idx + 1) for idx, h in enumerate(hits, start=1))
                ideal_hits = [1] * min(4, len(gold_docs))
                idcg = sum(1.0 / math.log2(idx + 1) for idx in range(1, len(ideal_hits) + 1))
                ndcg4_list.append(dcg / idcg if idcg > 0 else 0.0)

            return {
                "p_at_1": round(statistics.mean(p1_list), 4),
                "p_at_4": round(statistics.mean(p4_list), 4),
                "r_at_4": round(statistics.mean(r4_list), 4),
                "mrr": round(statistics.mean(mrr_list), 4),
                "ndcg_at_4": round(statistics.mean(ndcg4_list), 4),
                "mean_latency_ms": round(statistics.mean(lat_list), 3),
            }

        results.append({
            "w_c": w_c,
            "w_o": w_o,
            "total_chunks": len(all_chunks),
            "index_ms": round(idx_ms, 2),
            "lexical": eval_mode("lexical"),
            "fts5_bm25": eval_mode("fts5_bm25"),
            "hybrid": eval_mode("hybrid"),
        })
        conn.close()

    return {
        "corpus_files": len(docs),
        "corpus_words": total_words,
        "query_count": len(queries),
        "configs": results,
    }


if __name__ == "__main__":
    out = {
        "exp1_runtime": run_exp1(),
        "exp2_retrieval": run_exp2(),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
