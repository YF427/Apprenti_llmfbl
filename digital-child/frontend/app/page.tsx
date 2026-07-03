"use client";
import { useEffect, useState } from "react";
import { getGaps, getOverview, sendChat, triggerCycle } from "@/lib/api";

function Stat({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-xl bg-slate-900 border border-slate-800 p-4">
      <div className="text-2xl font-bold text-emerald-400">{value ?? "—"}</div>
      <div className="text-xs text-slate-400 mt-1">{label}</div>
    </div>
  );
}

export default function Dashboard() {
  const [overview, setOverview] = useState<any>(null);
  const [gaps, setGaps] = useState<any[]>([]);
  const [chat, setChat] = useState<{ role: string; text: string; conf?: number }[]>([]);
  const [input, setInput] = useState("");
  const [convId, setConvId] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);

  const refresh = async () => {
    try {
      setOverview(await getOverview());
      setGaps(await getGaps());
    } catch {}
  };

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 15000);
    return () => clearInterval(t);
  }, []);

  const ask = async () => {
    if (!input.trim() || busy) return;
    const q = input;
    setInput("");
    setChat((c) => [...c, { role: "user", text: q }]);
    setBusy(true);
    try {
      const r = await sendChat(q, convId);
      setConvId(r.conversation_id);
      setChat((c) => [...c, { role: "child", text: r.answer, conf: r.confidence }]);
    } catch (e: any) {
      setChat((c) => [...c, { role: "child", text: `(erreur: ${e.message})` }]);
    }
    setBusy(false);
    refresh();
  };

  const g = overview?.graph || {};
  return (
    <main className="max-w-6xl mx-auto p-6 space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">🧒 Digital Child</h1>
          <p className="text-sm text-slate-400">Organisme d'apprentissage autonome — V1 « L'Éveil »</p>
        </div>
        <button
          onClick={() => triggerCycle().then(refresh)}
          className="rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-sm font-medium"
        >
          📚 Étudier maintenant
        </button>
      </header>

      <section className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <Stat label="Documents lus" value={overview?.documents} />
        <Stat label="Épisodes vécus" value={overview?.episodes} />
        <Stat label="Concepts" value={g.concepts} />
        <Stat label="Croyances" value={g.claims} />
        <Stat label="Lacunes ouvertes" value={overview?.open_gaps} />
        <Stat label="Exemples prêts" value={overview?.dataset_ready} />
      </section>

      <section className="grid md:grid-cols-2 gap-6">
        <div className="rounded-xl bg-slate-900 border border-slate-800 p-4">
          <h2 className="font-semibold mb-3">🎯 Ce qui l'intrigue (lacunes prioritaires)</h2>
          <ul className="space-y-2 text-sm">
            {gaps.slice(0, 8).map((gap) => (
              <li key={gap.id} className="flex gap-2">
                <span className="text-amber-400 shrink-0">p={gap.priority.toFixed(2)}</span>
                <span className="text-slate-300">
                  <span className="text-slate-500">[{gap.kind}]</span> {gap.description}
                </span>
              </li>
            ))}
            {gaps.length === 0 && <li className="text-slate-500">Aucune lacune — il explore librement.</li>}
          </ul>
        </div>

        <div className="rounded-xl bg-slate-900 border border-slate-800 p-4">
          <h2 className="font-semibold mb-3">🧠 Derniers apprentissages</h2>
          <ul className="space-y-2 text-sm">
            {(overview?.recent_learnings || []).map((e: any, i: number) => (
              <li key={i} className="text-slate-300">
                <span className="text-emerald-400">◆ {e.salience?.toFixed(2)}</span> {e.synthesis}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="rounded-xl bg-slate-900 border border-slate-800 p-4">
        <h2 className="font-semibold mb-3">💬 Parler à l'enfant</h2>
        <div className="space-y-2 max-h-72 overflow-y-auto mb-3 text-sm">
          {chat.map((m, i) => (
            <div key={i} className={m.role === "user" ? "text-right" : ""}>
              <span
                className={`inline-block rounded-lg px-3 py-2 max-w-[85%] ${
                  m.role === "user" ? "bg-blue-900/60" : "bg-slate-800"
                }`}
              >
                {m.text}
                {m.conf !== undefined && (
                  <span className={`ml-2 text-xs ${m.conf < 0.55 ? "text-amber-400" : "text-emerald-400"}`}>
                    conf {(m.conf * 100).toFixed(0)}%{m.conf < 0.55 && " → il va étudier ça"}
                  </span>
                )}
              </span>
            </div>
          ))}
        </div>
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && ask()}
            placeholder="Pose-lui une question…"
            className="flex-1 rounded-lg bg-slate-800 border border-slate-700 px-3 py-2 text-sm outline-none focus:border-emerald-500"
          />
          <button onClick={ask} disabled={busy} className="rounded-lg bg-slate-700 hover:bg-slate-600 px-4 text-sm">
            {busy ? "…" : "Envoyer"}
          </button>
        </div>
      </section>

      <section className="rounded-xl bg-slate-900 border border-slate-800 p-4">
        <h2 className="font-semibold mb-2">📖 En cours d'étude</h2>
        <ul className="text-sm text-slate-300 space-y-1">
          {(overview?.current_studies || []).map((s: any, i: number) => (
            <li key={i}>
              <span className={s.status === "done" ? "text-emerald-400" : "text-amber-400"}>
                [{s.status}]
              </span>{" "}
              {s.topic}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
