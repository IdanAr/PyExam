// ============ Results screen ============

const ScoreRing = ({ score, size = 180 }) => {
  const pct = score / 100;
  const R = size / 2 - 10;
  const C = 2 * Math.PI * R;
  const color = score >= 80 ? "var(--ok)" : score >= 60 ? "var(--warn)" : "var(--err)";
  return (
    <div style={{ position: "relative", width: size, height: size }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle cx={size / 2} cy={size / 2} r={R} fill="none" stroke="var(--line)" strokeWidth="8" />
        <circle
          cx={size / 2} cy={size / 2} r={R} fill="none"
          stroke={color} strokeWidth="8"
          strokeDasharray={C}
          strokeDashoffset={C * (1 - pct)}
          strokeLinecap="round"
          style={{ filter: `drop-shadow(0 0 8px ${color})`, transition: "stroke-dashoffset 800ms ease" }}
        />
      </svg>
      <div style={{
        position: "absolute", inset: 0, display: "grid", placeItems: "center",
        textAlign: "center",
      }}>
        <div>
          <div style={{
            fontSize: 52, fontWeight: 600, fontFamily: "var(--f-mono)",
            color: "var(--fg-0)", letterSpacing: -2, lineHeight: 1,
          }}>{score}</div>
          <div style={{ fontSize: 12, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 1, marginTop: 4 }}>/ 100</div>
        </div>
      </div>
    </div>
  );
};

const ResultsView = ({ exam, results, onRetry, onBack }) => {
  const mcqCorrect = results.mcq_results.filter(r => r.correct).length;
  const codeTotal = results.code_results.reduce((a, r) => a + r.score, 0);
  const verdict = results.score >= 80 ? { label: "Passed", color: "var(--ok)" } :
                  results.score >= 60 ? { label: "Almost there", color: "var(--warn)" } :
                                        { label: "Needs work", color: "var(--err)" };

  return (
    <div style={{ maxWidth: 1040, margin: "0 auto", padding: "32px 32px 80px" }}>
      {/* Summary */}
      <div style={{
        display: "grid",
        gridTemplateColumns: "220px 1fr",
        gap: 40,
        padding: "36px 40px",
        background: "linear-gradient(135deg, oklch(0.22 0.04 290) 0%, oklch(0.17 0.015 265) 65%)",
        border: "1px solid var(--line)",
        borderRadius: "var(--r-xl)",
        marginBottom: 32,
        alignItems: "center",
      }}>
        <ScoreRing score={results.score} />
        <div>
          <Tag color={verdict.color}>● {verdict.label.toUpperCase()}</Tag>
          <h1 style={{ margin: "10px 0 8px", fontSize: 32, fontWeight: 600, color: "var(--fg-0)", letterSpacing: -0.7 }}>
            Exam graded.
          </h1>
          <p style={{ margin: "0 0 22px", fontSize: 14, color: "var(--fg-2)", maxWidth: 460, lineHeight: 1.6 }}>
            Claude evaluated your submission against the expected outputs and answer key.  Mastered items won't appear in your next generated exam.
          </p>
          <div style={{ display: "flex", gap: 22, marginBottom: 22, flexWrap: "wrap" }}>
            <Stat label="MCQ" value={`${mcqCorrect}/${exam.mcq.length}`} sub={`${mcqCorrect * 2} pts`} />
            <Stat label="Code" value={`${codeTotal}/60`} sub={`${exam.code.length} problems`} />
            <Stat label="Time used" value="1:12:04" sub="of 1:45:00" />
            <Stat label="Newly mastered" value="19" sub="saved to history" />
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            <Btn variant="primary" size="md" icon="refresh" onClick={onRetry}>Generate new exam</Btn>
            <Btn variant="secondary" size="md" icon="arrow_left" onClick={onBack}>Back to dashboard</Btn>
          </div>
        </div>
      </div>

      {/* MCQ breakdown */}
      <section style={{ marginBottom: 32 }}>
        <SectionHeader icon="list" title="Multiple choice" subtitle={`${mcqCorrect} correct of ${exam.mcq.length} · 2 pts each`} />
        <div style={{
          display: "grid",
          gridTemplateColumns: "repeat(10, 1fr)",
          gap: 6,
          padding: 4,
          background: "var(--bg-1)",
          border: "1px solid var(--line)",
          borderRadius: "var(--r-lg)",
          marginBottom: 16,
        }}>
          {results.mcq_results.map((r, i) => (
            <div key={i} title={`Q${i+1}: ${r.correct ? "correct" : "wrong"}`} style={{
              aspectRatio: "1",
              borderRadius: "var(--r-sm)",
              background: r.correct ? "color-mix(in oklch, var(--ok) 18%, transparent)" : "color-mix(in oklch, var(--err) 18%, transparent)",
              border: `1px solid ${r.correct ? "color-mix(in oklch, var(--ok) 45%, transparent)" : "color-mix(in oklch, var(--err) 45%, transparent)"}`,
              display: "grid", placeItems: "center",
              fontFamily: "var(--f-mono)", fontSize: 11, fontWeight: 600,
              color: r.correct ? "var(--ok)" : "var(--err)",
            }}>
              {String(i + 1).padStart(2, "0")}
            </div>
          ))}
        </div>

        {/* wrong ones, expanded */}
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {results.mcq_results.map((r, i) => {
            if (r.correct) return null;
            const q = exam.mcq[i];
            return (
              <div key={i} style={{
                padding: "16px 20px",
                background: "var(--bg-1)",
                border: "1px solid color-mix(in oklch, var(--err) 30%, var(--line))",
                borderRadius: "var(--r-md)",
                display: "grid", gridTemplateColumns: "auto 1fr", gap: 16,
              }}>
                <div style={{
                  width: 32, height: 32, borderRadius: 8,
                  background: "color-mix(in oklch, var(--err) 20%, transparent)",
                  display: "grid", placeItems: "center",
                  color: "var(--err)",
                }}>
                  <Icon name="x" size={16} strokeWidth={2.5} />
                </div>
                <div>
                  <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 4 }}>
                    <span style={{ fontFamily: "var(--f-mono)", fontSize: 11, color: "var(--fg-3)" }}>Q{String(i + 1).padStart(2, "0")}</span>
                    <Tag color={window.SUBJECT_COLORS[q.subject]}>{q.subject}</Tag>
                  </div>
                  <p style={{ margin: "0 0 6px", fontSize: 14, color: "var(--fg-0)" }}>{q.question}</p>
                  <p style={{ margin: 0, fontSize: 13, color: "var(--fg-2)", lineHeight: 1.5 }}>
                    Correct answer: <span style={{ color: "var(--ok)", fontFamily: "var(--f-mono)", fontWeight: 600 }}>{r.correct_answer}</span> · {r.explanation}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Code breakdown */}
      <section>
        <SectionHeader icon="code" title="Code problems" subtitle={`${codeTotal} of 60 pts · 0–10 per problem`} />
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {results.code_results.map((r, i) => {
            const q = exam.code[i];
            const great = r.score >= 8;
            const partial = r.score >= 4 && r.score < 8;
            const color = great ? "var(--ok)" : partial ? "var(--warn)" : "var(--err)";
            const match = r.actual_output === q.expected_output;
            return (
              <div key={i} style={{
                background: "var(--bg-1)",
                border: "1px solid var(--line)",
                borderRadius: "var(--r-lg)",
                overflow: "hidden",
              }}>
                <div style={{
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                  padding: "14px 20px",
                  borderBottom: "1px solid var(--line-soft)",
                  background: "var(--bg-2)",
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <span style={{ fontFamily: "var(--f-mono)", fontSize: 11, color: "var(--fg-3)" }}>Code · {String(i + 1).padStart(2, "0")}</span>
                    <Tag color={window.SUBJECT_COLORS[q.subject]}>{q.subject}</Tag>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                    <div style={{
                      display: "flex", alignItems: "center", gap: 6,
                      fontFamily: "var(--f-mono)", fontSize: 12,
                      color, fontWeight: 600,
                    }}>
                      {great ? <Icon name="check" size={14} strokeWidth={2.5} /> : partial ? <Icon name="clock" size={14} /> : <Icon name="x" size={14} strokeWidth={2.5} />}
                      {r.score}/10
                    </div>
                  </div>
                </div>
                <div style={{ padding: "16px 20px", display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                  <OutputBox label="Expected" content={q.expected_output} tone="info" />
                  <OutputBox label="Your output" content={r.actual_output} tone={match ? "ok" : "err"} />
                </div>
                <div style={{
                  padding: "12px 20px 16px", fontSize: 12.5, color: "var(--fg-1)",
                  display: "flex", gap: 8, alignItems: "flex-start", lineHeight: 1.55,
                }}>
                  <Icon name="sparkle" size={13} stroke="var(--accent)" />
                  <span style={{ color: "var(--fg-2)" }}>
                    <span style={{ color: "var(--accent)", fontFamily: "var(--f-mono)", fontSize: 10.5, letterSpacing: 0.5, textTransform: "uppercase", marginRight: 6 }}>Feedback</span>
                    {r.explanation}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
};

const Stat = ({ label, value, sub }) => (
  <div>
    <div style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.6, textTransform: "uppercase", marginBottom: 4 }}>{label}</div>
    <div style={{ fontSize: 22, color: "var(--fg-0)", fontFamily: "var(--f-mono)", fontWeight: 600, lineHeight: 1, letterSpacing: -0.5 }}>{value}</div>
    <div style={{ fontSize: 11, color: "var(--fg-3)", marginTop: 4 }}>{sub}</div>
  </div>
);

const SectionHeader = ({ icon, title, subtitle }) => (
  <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 14 }}>
    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
      <Icon name={icon} size={16} stroke="var(--fg-2)" />
      <h2 style={{ margin: 0, fontSize: 18, fontWeight: 600, color: "var(--fg-0)" }}>{title}</h2>
    </div>
    <span style={{ fontSize: 12, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>{subtitle}</span>
  </div>
);

const OutputBox = ({ label, content, tone = "info" }) => {
  const colors = { info: "var(--info)", ok: "var(--ok)", err: "var(--err)" };
  const c = colors[tone];
  return (
    <div>
      <div style={{ fontSize: 10.5, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.5, textTransform: "uppercase", marginBottom: 6 }}>{label}</div>
      <pre style={{
        margin: 0, padding: "10px 12px",
        background: `color-mix(in oklch, ${c} 8%, var(--bg-inset))`,
        border: `1px solid color-mix(in oklch, ${c} 30%, transparent)`,
        borderRadius: "var(--r-sm)",
        fontFamily: "var(--f-mono)", fontSize: 12,
        color: c, lineHeight: 1.55, overflow: "auto", minHeight: 42,
      }}>{content}</pre>
    </div>
  );
};

Object.assign(window, { ResultsView });
