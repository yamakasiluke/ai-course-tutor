import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Course Tutor",
  description: "A low-bandwidth AI tutor for core school learning.",
  manifest: "/manifest.webmanifest"
};

export const viewport: Viewport = {
  themeColor: "#42675a",
  width: "device-width",
  initialScale: 1
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
