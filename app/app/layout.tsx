import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono, Noto_Sans_Tamil } from "next/font/google";
import "./globals.css";
import { appConfig } from "@/lib/config";
import { Providers } from "@/lib/providers";
import { Header } from "@/components/Header";
import { DisclaimerBanner } from "@/components/DisclaimerBanner";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
const notoTamil = Noto_Sans_Tamil({ variable: "--font-noto-tamil", subsets: ["tamil"], weight: ["400", "600"] });

export const metadata: Metadata = {
  title: `${appConfig.appName} — ${appConfig.tagline}`,
  description: appConfig.disclaimer,
  manifest: "/manifest.webmanifest",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0f6e5c",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} ${notoTamil.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-[var(--brand-bg)]">
        <Providers appConfig={appConfig}>
          <Header appName={appConfig.appName} appNameTamil={appConfig.appNameTamil} />
          <DisclaimerBanner appName={appConfig.appName} />
          <main className="flex-1">{children}</main>
        </Providers>
      </body>
    </html>
  );
}
