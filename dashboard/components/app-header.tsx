"use client"

import { Separator } from "@/components/ui/separator"
import { Badge } from "@/components/ui/badge"
import { CustomSidebarTrigger } from "@/components/custom-sidebar-trigger"
import { pageTitle } from "@/components/app-shared"

export function AppHeader({ pathname }: { pathname: string }) {
  return (
    <header className="sticky top-0 z-50 flex h-14 shrink-0 items-center justify-between gap-2 border-b bg-background px-4 md:px-6">
      <div className="flex items-center gap-3">
        <CustomSidebarTrigger />
        <Separator
          className="mr-2 h-4 data-[orientation=vertical]:self-center"
          orientation="vertical"
        />
        <h1 className="text-sm font-medium">{pageTitle(pathname)}</h1>
      </div>
      <Badge variant="outline">
        Data: Transfermarkt via Kaggle · to Jun 2026
      </Badge>
    </header>
  )
}
