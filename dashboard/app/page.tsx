import { PlayerListView } from "@/components/player-list-view";
import type { SP } from "@/lib/query";

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<SP>;
}) {
  return (
    <PlayerListView
      basePath="/"
      title="Rising Players"
      rising
      searchParams={await searchParams}
    />
  );
}
