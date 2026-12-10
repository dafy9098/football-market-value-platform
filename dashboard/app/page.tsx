"use client";

import { useEffect, useMemo, useState } from "react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type Player = {
  id: number;
  name: string;
  position: string;
  club: string;
  league: string;
  age: number;
  latest_market_value_eur: number;
};

type Valuation = {
  date: string;
  market_value_eur: number;
};

type PlayerDetail = Player & { valuations: Valuation[] };

type Metrics = {
  model_name: string;
  mae_log: number;
  r2: number;
  error_by_season: Record<string, number>;
  persistence_baseline?: {
    mae_log: number;
    r2: number;
  } | null;
  beats_persistence?: boolean | null;
};

type Prediction = {
  player_id: number;
  predicted_value_eur: number;
  difference_eur: number;
  is_undervalued: boolean;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `API request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

function euro(value: number): string {
  return new Intl.NumberFormat("en", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  }).format(value);
}

function ValueChart({ valuations }: { valuations: Valuation[] }) {
  const points = useMemo(() => {
    if (!valuations.length) return "";
    const values = valuations.map((item) => item.market_value_eur);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const spread = max - min || 1;
    return values
      .map((value, index) => {
        const x = valuations.length === 1 ? 50 : (index / (valuations.length - 1)) * 100;
        const y = 90 - ((value - min) / spread) * 80;
        return `${x},${y}`;
      })
      .join(" ");
  }, [valuations]);

  if (!valuations.length) {
    return <p className="empty">No valuation history is available.</p>;
  }

  return (
    <div>
      <svg className="chart" viewBox="0 0 100 100" role="img" aria-label="Market value history">
        <polyline points={points} fill="none" stroke="currentColor" strokeWidth="2.5" />
      </svg>
      <div className="chart-labels">
        <span>{new Date(valuations[0].date).toLocaleDateString()}</span>
        <span>{euro(valuations[valuations.length - 1].market_value_eur)}</span>
      </div>
    </div>
  );
}

export default function Home() {
  const [players, setPlayers] = useState<Player[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<PlayerDetail | null>(null);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    Promise.all([
      request<{ items: Player[] }>("/players?limit=100"),
      request<Metrics>("/metrics"),
    ])
      .then(([page, modelMetrics]) => {
        if (!active) return;
        setPlayers(page.items);
        setSelectedId(page.items[0]?.id ?? null);
        setMetrics(modelMetrics);
      })
      .catch((cause: unknown) => {
        if (active) setError(cause instanceof Error ? cause.message : "Could not load dashboard data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (selectedId === null) return;
    let active = true;
    request<PlayerDetail>(`/players/${selectedId}`)
      .then((player) => {
        if (active) setDetail(player);
      })
      .catch((cause: unknown) => {
        if (active) setError(cause instanceof Error ? cause.message : "Could not load player details.");
      });
    return () => {
      active = false;
    };
  }, [selectedId]);

  const visiblePlayers = players.filter((player) =>
    `${player.name} ${player.club}`.toLowerCase().includes(search.toLowerCase()),
  );

  async function predict() {
    if (selectedId === null) return;
    setError("");
    try {
      setPrediction(
        await request<Prediction>("/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ player_id: selectedId }),
        }),
      );
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Prediction request failed.");
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">MARKET INTELLIGENCE</p>
          <h1>Player value tracker</h1>
        </div>
        <span className="status"><i /> Model API</span>
      </header>

      {error && <div className="alert" role="alert">{error}</div>}
      {loading ? (
        <p className="empty">Loading live data...</p>
      ) : (
        <div className="layout">
          <aside className="panel roster">
            <div className="panel-heading">
              <div><p className="eyebrow">SQUAD</p><h2>Players</h2></div>
              <span className="count">{visiblePlayers.length}</span>
            </div>
            <input
              aria-label="Search players"
              placeholder="Search name or club"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
            <div className="player-list">
              {visiblePlayers.map((player) => (
                <button
                  className={`player-row ${selectedId === player.id ? "selected" : ""}`}
                  key={player.id}
                  onClick={() => {
                    setSelectedId(player.id);
                    setPrediction(null);
                  }}
                >
                  <span className="player-mark">{player.name.slice(0, 1)}</span>
                  <span className="player-name">
                    <strong>{player.name}</strong><small>{player.club} / {player.position}</small>
                  </span>
                  <span className="player-value">{euro(player.latest_market_value_eur)}</span>
                </button>
              ))}
              {!visiblePlayers.length && <p className="empty">No matching players.</p>}
            </div>
          </aside>

          <section className="content">
            {detail && detail.id === selectedId ? (
              <>
                <section className="panel profile">
                  <div>
                    <p className="eyebrow">{detail.club} / {detail.league}</p>
                    <h2>{detail.name}</h2>
                    <p className="muted">{detail.position} <span>/</span> Age {detail.age}</p>
                  </div>
                  <div className="value-block">
                    <span className="muted">LATEST MARKET VALUE</span>
                    <strong>{euro(detail.latest_market_value_eur)}</strong>
                  </div>
                </section>

                <div className="cards">
                  <section className="panel">
                    <div className="panel-heading"><div><p className="eyebrow">HISTORY</p><h2>Market value</h2></div></div>
                    <ValueChart valuations={detail.valuations} />
                  </section>
                  <section className="panel">
                    <div className="panel-heading"><div><p className="eyebrow">MODEL OUTPUT</p><h2>Prediction</h2></div></div>
                    <button className="primary" onClick={predict}>Predict value</button>
                    {prediction && (
                      <div className="prediction">
                        <strong>{euro(prediction.predicted_value_eur)}</strong>
                        <span className={prediction.difference_eur >= 0 ? "positive" : "negative"}>
                          {prediction.difference_eur >= 0 ? "+" : ""}{euro(prediction.difference_eur)} vs latest
                        </span>
                        <small>{prediction.is_undervalued ? "Potentially undervalued" : "Within valuation range"}</small>
                      </div>
                    )}
                  </section>
                </div>

                {metrics && (
                  <section className="panel metrics">
                    <div className="panel-heading"><div><p className="eyebrow">VALIDATION</p><h2>Model metrics</h2></div><span className="badge">{metrics.model_name}</span></div>
                    <div className="metric-grid">
                      <div><span>R-squared / persistence</span><strong>{metrics.r2.toFixed(3)} / {metrics.persistence_baseline?.r2.toFixed(3) ?? "n/a"}</strong></div>
                      <div><span>Log MAE / persistence</span><strong>{metrics.mae_log.toFixed(3)} / {metrics.persistence_baseline?.mae_log.toFixed(3) ?? "n/a"}</strong></div>
                      <div><span>Seasons evaluated</span><strong>{Object.keys(metrics.error_by_season).length}</strong></div>
                      <div><span>Accuracy gate</span><strong className={metrics.beats_persistence ? "positive" : "negative"}>{metrics.beats_persistence ? "Pass" : "Not met"}</strong></div>
                    </div>
                  </section>
                )}
              </>
            ) : (
              <section className="panel empty">
                {selectedId === null ? "Select a player to view details." : "Loading player details..."}
              </section>
            )}
          </section>
        </div>
      )}
      <footer>Values and predictions are for academic demonstration only.</footer>
    </main>
  );
}
