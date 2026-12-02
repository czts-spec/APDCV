import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { Toaster } from "@/components/ui/toaster";
import { ThemeProvider } from "next-themes";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "QSCV(B2910BL)HFCV(Е7-12) — квазистатическая + ВЧ C–V",
  description:
    "Рабочее место квазистатических C–V измерений на Keysight B2910BL с ВЧ C–V (Е7-12, 1 МГц): паспорт программы, пошаговый регламент SMU, совмещённый опыт QS+HF (METHOD.pdf), заряд/секущая ёмкость, хвост и пропуски, энергия, неопределённость, журнал CSV и SCPI-скрипты.",
  keywords: [
    "QSCV",
    "HFCV",
    "B2910BL",
    "Е7-12",
    "E7-12",
    "quasi-static C-V",
    "HF C-V",
    "SMU",
    "Keysight",
    "Кун",
    "секущая ёмкость",
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ru" suppressHydrationWarning>
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased bg-background text-foreground`}
      >
        <ThemeProvider attribute="class" defaultTheme="light" enableSystem={false}>
          {children}
          <Toaster />
        </ThemeProvider>
      </body>
    </html>
  );
}
