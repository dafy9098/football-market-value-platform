import Link from "next/link";
import { Filters } from "@/components/filters";
import { Help } from "@/components/help";
import { IntroStrip } from "@/components/intro-strip";
import { RisingMap, type MapPoint } from "@/components/rising-map";
import { Panel, PanelHead, PlayerTable, StateBox } from "@/components/ui-bits";
import {
  excessPct,
  getJson,
  tryJson,
  type Meta,
  type PlayerPage,
} from "@/lib/api";
import { pageHref, parseQuery, toApiParams, type SP } from "@/lib/query";

const PAGE = 25;

export async function PlayerListView({
  basePath,
  title,
  rising,
  searchParams,
}: {
  basePath: string;
  title: string;
  rising: boolean;
  searchParams: SP;
}) {
  const q = parseQuery(searchParams, rising ? "excess" : "value");
  const flag = rising ? "Rising" : undefined;

  let page: PlayerPage;
  let map: PlayerPage | null = null;
  try {
    page = await getJson<PlayerPage>(
      `/players?${toApiParams(q, { limit: PAGE, offset: (q.page - 1) * PAGE, flag })}`,
    );
    if (rising)
      map = await tryJson<PlayerPage>(
        `/players?${toApiParams(q, { limit: 500, flag })}`,
      );
  } catch (e) {
    return (
      <StateBox title="Could not load players">
        The data service did not answer (
        {e instanceof Error ? e.message : "unknown error"}). Check that the
        backend is running, then reload.
      </StateBox>
    );
  }
  const meta = await tryJson<Meta>("/meta");

  const points: MapPoint[] = (map?.items ?? [])
    .map((p) => ({
      id: p.id,
      name: p.name,
      age: p.age,
      pct: excessPct(p.excess_growth) ?? NaN,
    }))
    .filter((p) => Number.isFinite(p.pct));

  const pages = Math.max(1, Math.ceil(page.total / PAGE));
  const from = page.total === 0 ? 0 : (q.page - 1) * PAGE + 1;
  const to = Math.min(q.page * PAGE, page.total);

  return (
    <div className="flex flex-col gap-5">
      <header className="flex flex-wrap items-center gap-3">
        <h1 className="display text-[52px]">{title}</h1>
        {rising && (
          <Help label="What is Rising?" title="What Is Rising?" accent>
            A player is Rising when the model expects his value to grow faster
            than at least 85% of his peers: same position, same age band, same
            league tier. Peers need 20 or more players and a value of at least
            €500k.{" "}
            <Link href="/model" className="font-semibold underline">
              Read the limits
            </Link>
          </Help>
        )}
      </header>

      {rising && <IntroStrip dataAsOf={meta?.data_as_of ?? null} />}

      <Filters basePath={basePath} showSortExcess />

      {page.total === 0 ? (
        <StateBox title="No players match">
          Try a wider age range, or clear the position and league filters.
        </StateBox>
      ) : (
        <div className="flex flex-wrap items-start gap-5">
          <Panel className="flex-[1.25_1_520px] p-2 pb-3.5">
            <div className="flex items-center justify-between px-3.5 pt-1.5 text-sm text-muted">
              <span>
                Showing {from} to {to} of {page.total.toLocaleString("en")}
              </span>
              <Help
                label="What does above peers mean?"
                title="What Does Above Peers Mean?"
                align="right"
              >
                How much faster the model expects this player to grow than the
                typical player in his peer group (same position, age band and
                league tier). +14% means 14 points above the peer median.
              </Help>
            </div>
            <PlayerTable players={page.items} />
            <nav
              aria-label="Pages"
              className="flex items-center justify-end gap-2 px-3.5 pt-3.5"
            >
              {q.page > 1 ? (
                <Link
                  href={pageHref(basePath, q, q.page - 1)}
                  className="min-h-11 rounded-xl border-[1.5px] border-hair px-4 py-3 text-[15px]"
                >
                  Previous
                </Link>
              ) : null}
              <span className="text-sm text-muted">
                Page {q.page} of {pages}
              </span>
              {q.page < pages ? (
                <Link
                  href={pageHref(basePath, q, q.page + 1)}
                  className="min-h-11 rounded-xl bg-ink px-4 py-3 text-[15px] font-semibold text-white"
                >
                  Next
                </Link>
              ) : null}
            </nav>
          </Panel>

          {rising && points.length > 0 && (
            <section className="min-w-0 flex-[1_1_380px] rounded-[20px] bg-tile p-3">
              <div className="rounded-[14px] bg-panel p-[18px]">
                <PanelHead
                  title="Rising Map"
                  help={
                    <Help
                      label="How to read the map"
                      title="How To Read The Map"
                      accent
                      align="right"
                    >
                      Each dot is a Rising player. Left to right is age. Higher
                      means the model expects faster growth than peers. Click a
                      dot to open the player.
                    </Help>
                  }
                />
                <RisingMap points={points} />
              </div>
            </section>
          )}
        </div>
      )}

      <p className="max-w-[900px] text-sm leading-normal text-muted">
        Predictions are estimates from past valuations, not advice.
      </p>
    </div>
  );
}
