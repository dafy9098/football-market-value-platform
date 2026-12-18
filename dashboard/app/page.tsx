"use client";

import { useEffect, useMemo, useState } from "react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const leagueLabels: Record<string, string> = {
  BE1: "Belgian Pro League",
  DK1: "Danish Superliga",
  ES1: "La Liga",
  FR1: "Ligue 1",
  GB1: "Premier League",
  GR1: "Greek Super League",
  IT1: "Serie A",
  L1: "Bundesliga",
  NL1: "Eredivisie",
  RU1: "Russian Premier League",
  SC1: "Scottish Premiership",
  TR1: "Turkish Süper Lig",
  UKR1: "Ukrainian Premier League",
};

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

function dateLabel(value: string): string {
  return new Intl.DateTimeFormat("en", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${value}T00:00:00Z`));
}

function ValueChart({ valuations }: { valuations: Valuation[] }) {
  const chartPoints = useMemo(() => {
    if (!valuations.length) return [];
    const values = valuations.map((item) => item.market_value_eur);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const spread = max - min || 1;
    return values.map((value, index) => ({
      x: valuations.length === 1 ? 300 : (index / (valuations.length - 1)) * 600,
      y: 90 - ((value - min) / spread) * 80,
    }));
  }, [valuations]);

  if (!valuations.length) {
    return <p className="empty">No valuation history is available.</p>;
  }

  return (
    <div>
      <svg className="chart" viewBox="0 0 600 100" role="img" aria-label="Market value history">
        <polyline
          points={chartPoints.map((point) => `${point.x},${point.y}`).join(" ")}
          fill="none"
          stroke="currentColor"
          strokeWidth="2.5"
        />
        {chartPoints.map((point, index) => (
          <circle
            key={`${valuations[index].date}-${index}`}
            cx={point.x}
            cy={point.y}
            r="1.8"
            fill="currentColor"
          >
            <title>
              {dateLabel(valuations[index].date)}: {euro(valuations[index].market_value_eur)}
            </title>
          </circle>
        ))}
      </svg>
      <div className="chart-labels">
        <span>{dateLabel(valuations[0].date)}</span>
        <span>{dateLabel(valuations[valuations.length - 1].date)}</span>
      </div>
      <div className="history-table" aria-label="Valuation history by date">
        <div className="history-table-head"><span>Date</span><span>Market value</span></div>
        <div className="history-list">
          {valuations.map((valuation, index) => (
            <div className="history-row" key={`${valuation.date}-${index}`}>
              <time dateTime={valuation.date}>{dateLabel(valuation.date)}</time>
              <strong>{euro(valuation.market_value_eur)}</strong>
            </div>
          ))}
        </div>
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
  const [selectedLeague, setSelectedLeague] = useState("all");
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
    request<Prediction>("/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ player_id: selectedId }),
    })
      .then((result) => {
        if (active) setPrediction(result);
      })
      .catch((cause: unknown) => {
        if (active) setError(cause instanceof Error ? cause.message : "Prediction request failed.");
      });
    return () => {
      active = false;
    };
  }, [selectedId]);

  const leagueOptions = useMemo(
    () => [...new Set(players.map((player) => player.league))].sort(),
    [players],
  );
  const visiblePlayers = players.filter((player) =>
    `${player.name} ${player.club}`.toLowerCase().includes(search.toLowerCase())
    && (selectedLeague === "all" || player.league === selectedLeague),
  );

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">MARKET INTELLIGENCE</p>
          <h1>Player value tracker</h1>
        </div>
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
            <div className="roster-filters">
              <input
                aria-label="Search players"
                placeholder="Search name or club"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
              <select
                aria-label="Filter by league"
                value={selectedLeague}
                onChange={(event) => setSelectedLeague(event.target.value)}
              >
                <option value="all">All leagues</option>
                {leagueOptions.map((league) => (
                  <option key={league} value={league}>
                    {leagueLabels[league] ?? league}
                  </option>
                ))}
              </select>
            </div>
            <div className="player-list">
              {visiblePlayers.map((player) => (
                <button
                  className={`player-row ${selectedId === player.id ? "selected" : ""}`}
                  key={player.id}
                  aria-pressed={selectedId === player.id}
                  onClick={() => {
                    setSelectedId(player.id);
                    setPrediction(null);
                    setError("");
                  }}
                >
                  <span className="player-pill-label">{player.name}</span>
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
                  <div className="side-panels">
                    <section className="panel prediction-panel">
                      <div className="panel-heading"><div><p className="eyebrow">MODEL OUTPUT</p><h2>Prediction</h2></div></div>
                      {prediction?.player_id === detail.id ? (
                        <div className="prediction">
                          <div className="prediction-main">
                            <span className="prediction-label">PREDICTED VALUE</span>
                            <strong>{euro(prediction.predicted_value_eur)}</strong>
                          </div>
                          <div className="prediction-comparison">
                            <span className="prediction-label">CHANGE VS CURRENT</span>
                            <div className={`prediction-change ${prediction.difference_eur >= 0 ? "positive" : "negative"}`}>
                              <span aria-hidden="true">
                                {prediction.difference_eur > 0 ? "▲" : prediction.difference_eur < 0 ? "▼" : "◆"}
                              </span>
                              <span>{prediction.difference_eur >= 0 ? "+" : ""}{euro(prediction.difference_eur)}</span>
                            </div>
                          </div>
                          <small className="prediction-status">{prediction.is_undervalued ? "Potentially undervalued" : "Within valuation range"}</small>
                        </div>
                      ) : (
                        <p className="empty">Calculating prediction...</p>
                      )}
                    </section>
                    <section className="panel stats-panel">
                      <div className="panel-heading"><div><p className="eyebrow">PLAYER STATS</p><h2>Coming soon</h2></div></div>
                      <div className="stats-placeholder" aria-hidden="true"><span /><span /><span /></div>
                      <p className="muted">Player statistics will be added here.</p>
                    </section>
                  </div>
                </div>

                {metrics && (
                  <section className="panel metrics">
                    <div className="panel-heading"><div><p className="eyebrow">VALIDATION</p><h2>Model metrics</h2></div><span className="badge">{metrics.model_name}</span></div>
                    <div className="metric-grid">
                      <div>
                        <span>R² · model / baseline</span>
                        <strong>{metrics.r2.toFixed(3)} / {metrics.persistence_baseline?.r2.toFixed(3) ?? "n/a"}</strong>
                        <small>Closer to 1 is better.</small>
                      </div>
                      <div>
                        <span>Log MAE · model / baseline</span>
                        <strong>{metrics.mae_log.toFixed(3)} / {metrics.persistence_baseline?.mae_log.toFixed(3) ?? "n/a"}</strong>
                        <small>Lower average log-scale error is better.</small>
                      </div>
                      <div>
                        <span>Holdout seasons</span>
                        <strong>{Object.keys(metrics.error_by_season).length}</strong>
                        <small>Years in chronological evaluation.</small>
                      </div>
                      <div>
                        <span>Compared with baseline</span>
                        <strong className={metrics.beats_persistence === true ? "positive" : metrics.beats_persistence === false ? "negative" : ""}>
                          {metrics.beats_persistence === true ? "Outperforms" : metrics.beats_persistence === false ? "Does not outperform" : "Unavailable"}
                        </strong>
                        <small>Checks both R² and log MAE.</small>
                      </div>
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
