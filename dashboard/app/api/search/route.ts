import { NextResponse, type NextRequest } from "next/server"
import { API_URL } from "@/lib/api"

/** Player search for the browser. The dashboard server calls the API, so CORS never applies. */
export async function GET(request: NextRequest) {
  const q = (request.nextUrl.searchParams.get("q") ?? "").trim().slice(0, 80)
  if (q.length < 2) return NextResponse.json({ items: [] })
  try {
    const r = await fetch(
      `${API_URL}/players?search=${encodeURIComponent(q)}&limit=6`,
      { next: { revalidate: 300 } }
    )
    if (!r.ok) throw new Error(`API returned ${r.status}`)
    const page = await r.json()
    return NextResponse.json({ items: page.items })
  } catch (error) {
    console.error("Player search failed", error)
    return NextResponse.json({ items: [] }, { status: 502 })
  }
}
