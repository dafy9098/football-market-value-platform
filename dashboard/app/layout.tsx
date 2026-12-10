import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Football Market Value",
  description: "Player valuations and market value predictions",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
