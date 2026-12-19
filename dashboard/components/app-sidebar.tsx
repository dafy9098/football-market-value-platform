import Link from "next/link"
import { TrendingUpIcon } from "lucide-react"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { navItems } from "@/components/app-shared"

export function AppSidebar({ pathname }: { pathname: string }) {
  return (
    <Sidebar collapsible="icon" variant="inset">
      <SidebarHeader className="h-14 justify-center">
        <SidebarMenuButton asChild>
          <Link href="/">
            <TrendingUpIcon />
            <span className="font-display text-lg font-semibold tracking-tight">
              Football Market Value
            </span>
          </Link>
        </SidebarMenuButton>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarMenu>
            {navItems.map((item) => (
              <SidebarMenuItem key={item.href}>
                <SidebarMenuButton
                  asChild
                  isActive={
                    item.href === "/"
                      ? pathname === "/" || pathname.startsWith("/players/")
                      : pathname === item.href
                  }
                  tooltip={item.title}
                >
                  <Link href={item.href}>
                    {item.icon}
                    <span>{item.title}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter className="text-xs text-sidebar-foreground/70 group-data-[collapsible=icon]:hidden">
        Transfermarkt values are community opinions, not transfer prices. The
        model predicts that opinion.
      </SidebarFooter>
    </Sidebar>
  )
}
