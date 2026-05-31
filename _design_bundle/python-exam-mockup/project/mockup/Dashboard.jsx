// ============ Dashboard — pre-exam start screen ============

const Dashboard = ({ onGenerate, generating }) => {
  const totalSeen = window.MOCK_HISTORY.reduce((a, h) => a + h.total_questions, 0);
  const avgScore = Math.round(window.MOCK_HISTORY.reduce((a, h) => a + h.score, 0) / window.MOCK_HISTORY.length);

  return (
    <div style={{ maxWidth: 1040, margin: "0 auto", padding: "48px 32px 80px" }}>
      {/* hero */}
      <div style={{
        position: "relative",
        padding: "44px 44px 40px",
        borderRadius: "var(--r-xl)",
        background: "linear-gradient(135deg, oklch(0.22 0.04 290) 0%, oklch(0.17 0.015 265) 60%)",
        border: "1px solid var(--line)",
        overflow: "hidden",
        marginBottom: 40,
      }}>
        <div style={{
          position: "absolute", top: -80, right: -80,
          width: 280, height: 280, borderRadius: "50%",
          background: "radial-gradient(circle, var(--accent-glow), transparent 70%)",
          pointerEvents: "none",
        }} />
        <div style={{ position: "relative" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 18 }}>
            <Tag color="var(--accent)">◐ Ready to begin</Tag>
            <span style={{ fontSize: 12, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
              {window.MOCK_EXAM.mcq.length} MCQ + {window.MOCK_EXAM.code.length} code · 105 min · 100 pts
            </span>
          </div>
          <h1 style={{
            margin: "0 0 14px", fontSize: 38, fontWeight: 600, color: "var(--fg-0)",
            letterSpacing: -1, lineHeight: 1.1, maxWidth: 620,
          }}>
            Your personalised Python exam is ready to generate.
          </h1>
          <p style={{ margin: "0 0 28px", fontSize: 15, color: "var(--fg-2)", maxWidth: 560, lineHeight: 1.6 }}>
            Questions are drafted from your 16 notebooks covering control flow, data structures, NumPy, Pandas, Matplotlib and functions.  Recently-mastered items are automatically excluded.
          </p>
          <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
            <Btn variant="primary" size="lg" icon="sparkle" onClick={onGenerate} disabled={generating}>
              {generating ? "Generating exam…" : "Generate new exam"}
            </Btn>
            <Btn variant="ghost" size="lg" icon="history">View history</Btn>
          </div>
        </div>
      </div>

      {/* stat cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14, marginBottom: 40 }}>
        {[
          { label: "Sessions", value: window.MOCK_HISTORY.length, icon: "history", sub: "last 10 kept" },
          { label: "Questions seen", value: totalSeen, icon: "list", sub: "across all sessions" },
          { label: "Average score", value: `${avgScore}`, suffix: "/100", icon: "trophy", sub: "↑ 14 vs first session" },
          { label: "Mastery rate", value: "88%", icon: "zap", sub: "answered correctly" },
        ].map((s, i) => (
          <div key={i} style={{
            padding: "18px 20px",
            background: "var(--bg-1)",
            border: "1px solid var(--line)",
            borderRadius: "var(--r-lg)",
          }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
              <span style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.6, textTransform: "uppercase" }}>
                {s.label}
              </span>
              <Icon name={s.icon} size={14} stroke="var(--fg-3)" />
            </div>
            <div style={{ fontSize: 28, fontWeight: 600, color: "var(--fg-0)", letterSpacing: -0.5, fontFamily: "var(--f-mono)", lineHeight: 1 }}>
              {s.value}
              {s.suffix && <span style={{ fontSize: 14, color: "var(--fg-3)", fontWeight: 400 }}>{s.suffix}</span>}
            </div>
            <div style={{ fontSize: 11, color: "var(--fg-3)", marginTop: 6 }}>{s.sub}</div>
          </div>
        ))}
      </div>

      {/* subject mastery */}
      <section style={{ marginBottom: 40 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 18 }}>
          <h2 style={{ margin: 0, fontSize: 18, fontWeight: 600, color: "var(--fg-0)" }}>Subject mastery</h2>
          <span style={{ fontSize: 12, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
            mastered / seen · derived from question_history.json
          </span>
        </div>
        <div style={{
          background: "var(--bg-1)",
          border: "1px solid var(--line)",
          borderRadius: "var(--r-lg)",
          padding: 4,
        }}>
          {window.SUBJECT_MASTERY.map((s, i) => {
            const pct = Math.round((s.mastered / s.seen) * 100);
            const color = window.SUBJECT_COLORS[s.subject];
            return (
              <div key={i} style={{
                display: "grid",
                gridTemplateColumns: "180px 1fr 90px 60px",
                alignItems: "center",
                gap: 18,
                padding: "14px 18px",
                borderBottom: i < window.SUBJECT_MASTERY.length - 1 ? "1px solid var(--line-soft)" : "none",
              }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span style={{ width: 8, height: 8, borderRadius: "50%", background: color, boxShadow: `0 0 8px ${color}` }} />
                  <span style={{ color: "var(--fg-0)", fontSize: 13, fontWeight: 500 }}>{s.subject}</span>
                </div>
                <div style={{ height: 6, background: "var(--bg-inset)", borderRadius: 3, overflow: "hidden" }}>
                  <div style={{
                    height: "100%", width: `${pct}%`,
                    background: `linear-gradient(90deg, ${color}, color-mix(in oklch, ${color} 70%, white))`,
                    transition: "width 300ms",
                  }} />
                </div>
                <span style={{ fontFamily: "var(--f-mono)", fontSize: 12, color: "var(--fg-2)", textAlign: "right" }}>
                  {s.mastered} / {s.seen}
                </span>
                <span style={{ fontFamily: "var(--f-mono)", fontSize: 13, color: "var(--fg-0)", fontWeight: 500, textAlign: "right" }}>
                  {pct}%
                </span>
              </div>
            );
          })}
        </div>
      </section>

      {/* recent sessions */}
      <section>
        <h2 style={{ margin: "0 0 18px", fontSize: 18, fontWeight: 600, color: "var(--fg-0)" }}>Recent sessions</h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 14 }}>
          {window.MOCK_HISTORY.map((h, i) => (
            <div key={i} style={{
              padding: "18px 20px",
              background: "var(--bg-1)",
              border: "1px solid var(--line)",
              borderRadius: "var(--r-lg)",
              display: "flex", flexDirection: "column", gap: 10,
            }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontSize: 12, color: "var(--fg-3)", fontFamily: "var(--f-mono)" }}>
                  {h.date} · {h.time}
                </span>
                <Tag color={h.score >= 80 ? "var(--ok)" : h.score >= 60 ? "var(--warn)" : "var(--err)"}>
                  {h.score >= 80 ? "PASS" : h.score >= 60 ? "C" : "FAIL"}
                </Tag>
              </div>
              <div style={{ fontSize: 32, color: "var(--fg-0)", fontFamily: "var(--f-mono)", fontWeight: 600, letterSpacing: -1, lineHeight: 1 }}>
                {h.score}<span style={{ fontSize: 16, color: "var(--fg-3)", fontWeight: 400 }}>/100</span>
              </div>
              <div style={{ fontSize: 12, color: "var(--fg-2)" }}>
                {h.mastered} of {h.total_questions} mastered
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};

Object.assign(window, { Dashboard });
