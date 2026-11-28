import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Mobi 1565 | Fundação", description: "Laboratório de mobilidade urbana do Rio de Janeiro" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR"><body>{children}</body></html>;
}
