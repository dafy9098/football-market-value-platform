import "@fontsource/barlow/400.css";
import "@fontsource/barlow/500.css";
import "@fontsource/barlow/600.css";
import "@fontsource/barlow-condensed/800-italic.css";
import "./globals.css";
import { Shell } from "@/components/shell";
import { tryJson, type Meta } from "@/lib/api";

export const metadata = {
  title: "Value Scout",
  description:
    "Which football players are about to gain value faster than their peers.",
};

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const meta = await tryJson<Meta>("/meta");
  return (
    <html lang="en">
      <body>
        <Shell dataAsOf={meta?.data_as_of ?? null}>{children}</Shell>
      </body>
    </html>
  );
}
