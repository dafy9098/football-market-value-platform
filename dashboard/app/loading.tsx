export default function Loading() {
  return (
    <div role="status" aria-label="Loading" className="flex flex-col gap-5">
      <div className="h-[52px] w-72 rounded-xl bg-tile" />
      <div className="h-11 w-full rounded-xl bg-tile" />
      <div className="h-96 w-full rounded-[20px] bg-panel" />
    </div>
  );
}
