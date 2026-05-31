// ============ Main App — screens + state ============

const App = () => {
  const [screen, setScreen] = React.useState("exam"); // dashboard | exam | results
  const [activeIdx, setActiveIdx] = React.useState(0);
  const [answers, setAnswers] = React.useState({});
  const [flagged, setFlagged] = React.useState({});
  const [seconds, setSeconds] = React.useState(75 * 60 + 14); // mid-exam feel
  const [generating, setGenerating] = React.useState(false);
  const [showTweaks, setShowTweaks] = React.useState(false);
  const [accent, setAccent] = React.useState("violet");
  const [density, setDensity] = React.useState("comfortable");

  const exam = window.MOCK_EXAM;
  const totalQ = exam.mcq.length + exam.code.length;

  // tick
  React.useEffect(() => {
    if (screen !== "exam") return;
    const t = setInterval(() => setSeconds(s => Math.max(0, s - 1)), 1000);
    return () => clearInterval(t);
  }, [screen]);

  // accent color swap
  React.useEffect(() => {
    const map = {
      violet: { a: "oklch(0.72 0.18 290)", d: "oklch(0.55 0.16 290)", bg: "oklch(0.30 0.09 290 / 0.35)", glow: "oklch(0.72 0.18 290 / 0.45)" },
      cyan:   { a: "oklch(0.80 0.14 210)", d: "oklch(0.60 0.14 210)", bg: "oklch(0.30 0.09 210 / 0.35)", glow: "oklch(0.80 0.14 210 / 0.45)" },
      lime:   { a: "oklch(0.85 0.17 130)", d: "oklch(0.65 0.16 130)", bg: "oklch(0.30 0.09 130 / 0.35)", glow: "oklch(0.85 0.17 130 / 0.45)" },
      coral:  { a: "oklch(0.75 0.17 25)",  d: "oklch(0.58 0.16 25)",  bg: "oklch(0.30 0.09 25 / 0.35)",  glow: "oklch(0.75 0.17 25 / 0.45)" },
    };
    const c = map[accent];
    document.documentElement.style.setProperty("--accent", c.a);
    document.documentElement.style.setProperty("--accent-dim", c.d);
    document.documentElement.style.setProperty("--accent-bg", c.bg);
    document.documentElement.style.setProperty("--accent-glow", c.glow);
  }, [accent]);

  // answered flags (for sidebar)
  const answered = React.useMemo(() => {
    const arr = [];
    for (let i = 0; i < exam.mcq.length; i++) arr.push(answers[`m${i}`] != null);
    for (let i = 0; i < exam.code.length; i++) arr.push((answers[`c${i}`] || "").trim().length > 0);
    return arr;
  }, [answers, exam]);

  const setMcq = (i, v) => setAnswers(a => ({ ...a, [`m${i}`]: v }));
  const setCode = (i, v) => setAnswers(a => ({ ...a, [`c${i}`]: v }));

  // Seed some answers for a realistic mid-exam feel
  React.useEffect(() => {
    setAnswers({
      m0: "B", m1: "A", m3: "C", m4: "B", m5: "B", m6: "A",
      m8: "A", m10: "A",
      c0: "for i in range(0, 10, 2):\n    print(i)",
      c1: "print({c: (i+1)**2 for i, c in enumerate('abc')})",
    });
  }, []);

  // listeners for tweaks
  React.useEffect(() => {
    const onMsg = (e) => {
      if (e.data?.type === "__activate_edit_mode") setShowTweaks(true);
      if (e.data?.type === "__deactivate_edit_mode") setShowTweaks(false);
    };
    window.addEventListener("message", onMsg);
    window.parent.postMessage({ type: "__edit_mode_available" }, "*");
    return () => window.removeEventListener("message", onMsg);
  }, []);

  // Render active question content
  const renderActive = () => {
    if (activeIdx < exam.mcq.length) {
      const i = activeIdx;
      return (
        <MCQCard
          q={exam.mcq[i]}
          idx={i}
          total={exam.mcq.length}
          answer={answers[`m${i}`]}
          onAnswer={(v) => setMcq(i, v)}
        />
      );
    } else {
      const i = activeIdx - exam.mcq.length;
      return (
        <CodeCard
          q={exam.code[i]}
          idx={i}
          total={exam.code.length}
          answer={answers[`c${i}`] || ""}
          onAnswer={(v) => setCode(i, v)}
        />
      );
    }
  };

  const go = (dir) => setActiveIdx(i => Math.max(0, Math.min(totalQ - 1, i + dir)));

  // ============ Dashboard screen ============
  if (screen === "dashboard") {
    return (
      <div style={{ minHeight: "100vh", position: "relative", zIndex: 1 }}>
        <TopBar onScreenChange={setScreen} screen={screen} />
        <Dashboard
          onGenerate={() => {
            setGenerating(true);
            setTimeout(() => { setGenerating(false); setScreen("exam"); setActiveIdx(0); }, 1200);
          }}
          generating={generating}
        />
        {showTweaks && <TweaksPanel accent={accent} setAccent={setAccent} density={density} setDensity={setDensity} screen={screen} setScreen={setScreen} />}
      </div>
    );
  }

  // ============ Results screen ============
  if (screen === "results") {
    return (
      <div style={{ minHeight: "100vh", position: "relative", zIndex: 1 }}>
        <TopBar onScreenChange={setScreen} screen={screen} />
        <ResultsView
          exam={exam}
          results={window.MOCK_RESULTS}
          onRetry={() => { setScreen("dashboard"); }}
          onBack={() => setScreen("dashboard")}
        />
        {showTweaks && <TweaksPanel accent={accent} setAccent={setAccent} density={density} setDensity={setDensity} screen={screen} setScreen={setScreen} />}
      </div>
    );
  }

  // ============ Exam screen ============
  return (
    <div style={{ display: "grid", gridTemplateColumns: "280px 1fr", minHeight: "100vh", position: "relative", zIndex: 1 }}>
      <Sidebar
        exam={exam}
        activeIdx={activeIdx}
        answered={answered}
        flagged={flagged}
        onSelect={setActiveIdx}
      />
      <main style={{ display: "flex", flexDirection: "column", minWidth: 0 }}>
        <Header
          seconds={seconds}
          totalSeconds={105 * 60}
          examTitle="Generated exam · Session 04"
          generatedAt="14:22:08"
          onSubmit={() => setScreen("results")}
          onFlag={() => setFlagged(f => ({ ...f, [activeIdx]: !f[activeIdx] }))}
          isFlagged={flagged[activeIdx]}
        />
        <div style={{
          flex: 1,
          padding: density === "compact" ? "20px 32px 120px" : "32px 48px 140px",
          maxWidth: 960, width: "100%", margin: "0 auto",
        }}>
          {renderActive()}
        </div>

        {/* floating nav footer */}
        <div style={{
          position: "sticky", bottom: 0,
          padding: "14px 48px",
          borderTop: "1px solid var(--line)",
          background: "color-mix(in oklch, var(--bg-0) 80%, transparent)",
          backdropFilter: "blur(12px)",
          display: "flex", justifyContent: "space-between", alignItems: "center",
          zIndex: 5,
        }}>
          <Btn variant="secondary" size="md" icon="arrow_left" onClick={() => go(-1)} disabled={activeIdx === 0}>
            Previous
          </Btn>
          <div style={{
            display: "flex", gap: 3, alignItems: "center", flex: 1, justifyContent: "center",
          }}>
            {Array.from({ length: totalQ }).map((_, i) => (
              <button
                key={i}
                onClick={() => setActiveIdx(i)}
                style={{
                  width: i === activeIdx ? 18 : 6,
                  height: 6,
                  borderRadius: 3,
                  background: i === activeIdx ? "var(--accent)"
                    : answered[i] ? "color-mix(in oklch, var(--ok) 60%, transparent)"
                    : "var(--line)",
                  border: "none",
                  cursor: "pointer",
                  transition: "all 180ms ease",
                  padding: 0,
                  boxShadow: i === activeIdx ? "0 0 8px var(--accent-glow)" : "none",
                }}
              />
            ))}
          </div>
          <Btn variant="primary" size="md" iconRight="arrow_right" onClick={() => go(1)} disabled={activeIdx === totalQ - 1}>
            Next question
          </Btn>
        </div>
      </main>

      {showTweaks && <TweaksPanel accent={accent} setAccent={setAccent} density={density} setDensity={setDensity} screen={screen} setScreen={setScreen} />}
    </div>
  );
};

// ============ Top bar (for dashboard/results) ============
const TopBar = ({ onScreenChange, screen }) => (
  <header style={{
    display: "flex", justifyContent: "space-between", alignItems: "center",
    padding: "16px 32px",
    borderBottom: "1px solid var(--line)",
    background: "color-mix(in oklch, var(--bg-0) 70%, transparent)",
    backdropFilter: "blur(12px)",
    position: "sticky", top: 0, zIndex: 10,
  }}>
    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
      <div style={{
        width: 30, height: 30, borderRadius: 8,
        background: "linear-gradient(135deg, var(--accent), oklch(0.55 0.18 250))",
        display: "grid", placeItems: "center", color: "white",
        boxShadow: "0 0 20px var(--accent-glow)",
      }}>
        <Icon name="bolt" size={16} strokeWidth={2} />
      </div>
      <div style={{ lineHeight: 1.15 }}>
        <div style={{ fontWeight: 600, color: "var(--fg-0)", fontSize: 14 }}>Pyxam</div>
        <div style={{ fontSize: 10.5, color: "var(--fg-3)", letterSpacing: 0.6, textTransform: "uppercase", fontFamily: "var(--f-mono)" }}>Python Exam Platform</div>
      </div>
    </div>
    <nav style={{ display: "flex", gap: 4, padding: 4, background: "var(--bg-1)", border: "1px solid var(--line)", borderRadius: 999 }}>
      {[
        { k: "dashboard", label: "Dashboard", icon: "grid" },
        { k: "exam", label: "Exam", icon: "book" },
        { k: "results", label: "Results", icon: "chart" },
      ].map(t => (
        <button key={t.k} onClick={() => onScreenChange(t.k)} style={{
          display: "flex", alignItems: "center", gap: 6,
          padding: "6px 14px", borderRadius: 999, border: "none",
          fontSize: 12, fontWeight: 500, fontFamily: "inherit",
          background: screen === t.k ? "var(--bg-3)" : "transparent",
          color: screen === t.k ? "var(--fg-0)" : "var(--fg-2)",
          cursor: "pointer",
        }}>
          <Icon name={t.icon} size={12} /> {t.label}
        </button>
      ))}
    </nav>
    <Btn variant="secondary" size="sm" icon="settings">Settings</Btn>
  </header>
);

// ============ Tweaks ============
const TweaksPanel = ({ accent, setAccent, density, setDensity, screen, setScreen }) => (
  <div style={{
    position: "fixed", bottom: 20, right: 20, zIndex: 100,
    width: 260, padding: 16,
    background: "var(--bg-1)", border: "1px solid var(--line)",
    borderRadius: "var(--r-lg)", boxShadow: "var(--shadow-2)",
  }}>
    <div style={{ fontSize: 11, color: "var(--fg-3)", fontFamily: "var(--f-mono)", letterSpacing: 0.8, textTransform: "uppercase", marginBottom: 12, display: "flex", alignItems: "center", gap: 6 }}>
      <Icon name="settings" size={12} /> Tweaks
    </div>
    <TweakRow label="Screen">
      <SegBtns options={[["dashboard","Dash"],["exam","Exam"],["results","Results"]]} value={screen} onChange={setScreen} />
    </TweakRow>
    <TweakRow label="Accent">
      <div style={{ display: "flex", gap: 6 }}>
        {[["violet","oklch(0.72 0.18 290)"],["cyan","oklch(0.80 0.14 210)"],["lime","oklch(0.85 0.17 130)"],["coral","oklch(0.75 0.17 25)"]].map(([k,c]) => (
          <button key={k} onClick={() => setAccent(k)} title={k} style={{
            width: 28, height: 28, borderRadius: 8,
            background: c, border: accent === k ? "2px solid white" : "1px solid var(--line)",
            cursor: "pointer", boxShadow: accent === k ? `0 0 12px ${c}` : "none",
          }} />
        ))}
      </div>
    </TweakRow>
    <TweakRow label="Density">
      <SegBtns options={[["compact","Compact"],["comfortable","Comfort"]]} value={density} onChange={setDensity} />
    </TweakRow>
  </div>
);

const TweakRow = ({ label, children }) => (
  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, fontSize: 12, color: "var(--fg-2)" }}>
    <span>{label}</span>
    {children}
  </div>
);

const SegBtns = ({ options, value, onChange }) => (
  <div style={{ display: "flex", background: "var(--bg-inset)", borderRadius: 6, padding: 2, gap: 2 }}>
    {options.map(([k, l]) => (
      <button key={k} onClick={() => onChange(k)} style={{
        padding: "4px 10px", border: "none", borderRadius: 4,
        fontSize: 11, fontFamily: "inherit",
        background: value === k ? "var(--bg-3)" : "transparent",
        color: value === k ? "var(--fg-0)" : "var(--fg-2)",
        cursor: "pointer",
      }}>{l}</button>
    ))}
  </div>
);

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
