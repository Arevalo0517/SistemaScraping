import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Link from "next/link";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = { title: "PriceIntel" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es" className="dark">
      <body className={`${inter.className} bg-gray-950 text-gray-100 min-h-screen`}>
        <nav className="border-b border-gray-800 px-6 py-3 flex items-center gap-6 sticky top-0 bg-gray-950 z-10">
          <span className="text-purple-400 font-bold text-lg">⚡ PriceIntel</span>
          {[
            { href: "/", label: "Dashboard" },
            { href: "/watchlist", label: "Watchlist" },
            { href: "/products", label: "Productos" },
            { href: "/coupons", label: "Cupones" },
            { href: "/alerts", label: "Alertas" },
          ].map(({ href, label }) => (
            <Link
              key={href}
              href={href}
              className="text-gray-400 hover:text-white text-sm transition-colors"
            >
              {label}
            </Link>
          ))}
        </nav>
        <main className="p-6 max-w-7xl mx-auto">{children}</main>
      </body>
    </html>
  );
}
