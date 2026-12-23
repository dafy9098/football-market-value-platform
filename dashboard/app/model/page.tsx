import { Help } from "@/components/help";
import { Panel, PanelHead, StateBox, Tile } from "@/components/ui-bits";
import { tryJson, type Insights } from "@/lib/api";

const pct = (v: number, d = 1) =>
  `${v >= 0 ? "+" : "−"}${Math.abs(v * 100).toFixed(d)}%`;

export default async function ModelPage() {
  const insights = await tryJson<Insights>("/insights");
  const m = insights?.model;
  if (!m) {
    return (
      <StateBox title="Model results are not available">
        The evaluation results were not shipped with this deployment. Run the
        evaluation and build_insights scripts, then redeploy.
      </StateBox>
    );
  }
  const name = m.chosen_model;
  const summary = m.summary[name];
  const folds = m.folds.filter((f) => !f.final && f.models[name]);
  const final = m.folds.find((f) => f.final && f.models[name]);
  const boot = m.bootstrap[name];
  const weakest = folds.reduce(
    (a, b) => (b.models[name].skill < a.models[name].skill ? b : a),
    folds[0],
  );
  const maxAbs = Math.max(
    ...folds.map((f) => Math.abs(f.models[name].skill)),
    0.01,
  );

  const rules = ["model", "momentum", "age_only"] as const;
  const rulingFolds = m.rising.filter((r) => !r.final);
  const avg = (rule: string) =>
    rulingFolds.reduce((s, r) => s + (r.rules[rule]?.excess_vs_peers ?? 0), 0) /
    Math.max(rulingFolds.length, 1);
  const labels: Record<string, string> = {
    model: "Model",
    momentum: "Momentum",
    age_only: "Age Only",
  };
  const maxRule = Math.max(...rules.map(avg), 0.01);

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-wrap items-center gap-3">
        <h1 className="display text-[52px]">Model and Limits</h1>
        <Help
          label="What is skill against persistence?"
          title="Skill Against Persistence"
          accent
        >
          The simplest guess is that a value stays the same until the next
          valuation. Skill is how much smaller the model’s average error is than
          that guess: 0% means no better, +8% means 8% less error.
        </Help>
      </header>

      <section className="grid grid-cols-[repeat(auto-fit,minmax(220px,1fr))] gap-5">
        {final && (
          <Tile label="Skill Vs Persistence, 2025 to 26">
            <span className="inline-block rounded-full bg-rise px-3.5 py-1 text-[36px]">
              {pct(final.models[name].skill)}
            </span>
          </Tile>
        )}
        {summary && (
          <Tile label={`Mean Across ${summary.folds} Yearly Folds`}>
            {pct(summary.mean_skill)}
          </Tile>
        )}
        {summary && <Tile label="Worst Year">{pct(summary.worst_skill)}</Tile>}
      </section>

      <div className="flex flex-wrap items-start gap-5">
        <Panel className="flex-[1.3_1_480px]">
          <PanelHead
            title="Skill per Test Year"
            help={
              <Help
                label="Why do the years differ?"
                title="Why Do The Years Differ?"
                align="right"
              >
                Each bar retrains the model on data before that year and tests
                it on that year. Years differ because the market differs.{" "}
                {weakest && `The weakest year here is ${weakest.fold}.`} We do
                not claim to know why.
              </Help>
            }
          />
          <div
            role="img"
            aria-label={`Skill against persistence per test year for ${name}`}
            className="flex h-[260px] items-end gap-4 border-b-2 border-ink bg-[#fafaf8] px-2.5"
          >
            {folds.map((f) => {
              const s = f.models[name].skill;
              return (
                <div
                  key={f.fold}
                  className="flex min-w-0 flex-1 flex-col items-center gap-1"
                >
                  <span className="text-sm font-semibold">{pct(s)}</span>
                  <div
                    style={{
                      height: Math.max(4, (Math.abs(s) / maxAbs) * 190),
                    }}
                    className={`w-full rounded-t-lg border-[1.5px] border-b-0 border-ink ${s >= 0 ? "bg-rise" : "bg-fall"}`}
                  />
                </div>
              );
            })}
          </div>
          <div className="flex gap-4 px-2.5 pt-1.5 text-sm text-muted">
            {folds.map((f) => (
              <span key={f.fold} className="min-w-0 flex-1 text-center">
                {f.fold}
              </span>
            ))}
          </div>
          <p className="mt-2.5 text-sm text-muted">
            Baseline is zero: the value simply stays the same. Taller is better.
          </p>
        </Panel>

        <Panel className="flex min-w-0 flex-[1_1_320px] flex-col gap-3.5">
          <PanelHead
            title="Rising Rule, Backtest"
            help={
              <Help
                label="How was the Rising rule tested?"
                title="How Was The Rising Rule Tested?"
                align="right"
              >
                For each test year, every rule flags its top 15% of eligible
                players (value of €500k or more). We then look at their next
                real valuation and subtract what their peers did. Longer bar
                means players the rule picked grew more than their peers.
              </Help>
            }
          />
          {rules.map((r) => (
            <div key={r} className="flex flex-col gap-1.5">
              <div className="flex justify-between text-[15px]">
                <span>{labels[r]}</span>
                <span className="font-semibold">{pct(avg(r))}</span>
              </div>
              <div
                style={{ width: `${Math.max(4, (avg(r) / maxRule) * 96)}%` }}
                className={`h-5 rounded-md border-[1.5px] border-ink ${r === "model" ? "bg-rise" : "bg-tile"}`}
              />
            </div>
          ))}
          <p className="text-sm leading-normal text-muted">
            Extra growth beyond peers, averaged over {rulingFolds.length} test
            years, for the top 15% each rule flagged.
          </p>
        </Panel>
      </div>

      <Panel>
        <PanelHead
          title="Limits"
          help={
            <Help
              label="Why list limits?"
              title="Why List Limits?"
              align="right"
            >
              Naming where the model is weak tells you where not to lean on it.
            </Help>
          }
        />
        <div className="grid grid-cols-[repeat(auto-fit,minmax(260px,1fr))] gap-3">
          {[
            [
              "Results Differ By Year",
              weakest
                ? `${weakest.fold} was the weakest year (${pct(weakest.models[name].skill)}). Skill stays positive, but it is not steady.`
                : "",
            ],
            [
              "Many Players Barely Move",
              "About 3 in 10 next valuations equal the current one, so gains over simply keeping the value are modest.",
            ],
            [
              "No Contract Data",
              "Only each player’s current contract is known, so contract length is left out of the model.",
            ],
            [
              "Final Test Was Seen",
              "The 2025 to 26 results were looked at while choosing the model, so treat them as optimistic.",
            ],
            ...(boot
              ? [
                  [
                    "Uncertainty",
                    `The 95% interval of the final-test error gain is ${boot.low.toFixed(3)} to ${boot.high.toFixed(3)} (log error).`,
                  ],
                ]
              : []),
          ].map(([t, d]) => (
            <div key={t} className="rounded-[14px] bg-canvas px-4 py-3.5">
              <div className="font-semibold">{t}</div>
              <div className="mt-1 text-[15px] leading-normal text-[#2b2b29]">
                {d}
              </div>
            </div>
          ))}
        </div>
      </Panel>
    </div>
  );
}
