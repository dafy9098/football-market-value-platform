import type { ReactNode } from "react"
import { ActivityIcon, UsersIcon } from "lucide-react"

export type NavItem = { title: string; href: string; icon: ReactNode }

export const navItems: NavItem[] = [
  { title: "Players", href: "/", icon: <UsersIcon /> },
  { title: "Model & predictions", href: "/model", icon: <ActivityIcon /> },
]

export function pageTitle(pathname: string): string {
  if (pathname.startsWith("/players/")) return "Player detail"
  return navItems.find((item) => item.href === pathname)?.title ?? "Players"
}
