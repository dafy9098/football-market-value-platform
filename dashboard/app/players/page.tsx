import { PlayerListView } from "@/components/player-list-view";
import type { SP } from "@/lib/query";

export default async function AllPlayers({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  return (
    <PlayerListView
      basePath="/players"
      title="All Players"
      rising={false}
      searchParams={await searchParams}
    />
  );
}
