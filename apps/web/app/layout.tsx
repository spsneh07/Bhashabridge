import "@fontsource-variable/plus-jakarta-sans/index.css";
import "@fontsource-variable/noto-sans-devanagari/index.css";
import "katex/dist/katex.min.css";
import "./globals.css";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { Button, Help } from "./ui";
import { connection } from "next/server";
import { restrictedDemo } from "../demo-mode";

export const metadata = { title: "BhashaBridge | Learn in your language" };
export default async function Layout({ children }: { children: React.ReactNode }) {
  await connection();
  const restricted = restrictedDemo();
  return (
    <html lang="en">
      <body>
        <a className="sr-only focus:not-sr-only" href="#main">
          Skip to content
        </a>
        {!restricted && <header>
          <nav className="wrap flex items-center justify-between">
            <Link href="/" className="brand">
              <svg
                width="38"
                height="36"
                viewBox="0 0 40 36"
                fill="none"
                aria-hidden
              >
                <path
                  d="M3 27V9Q12 8 20 15Q28 8 37 9V27Q28 26 20 33Q12 26 3 27Z"
                  fill="#087F78"
                />
                <path d="M7 22Q20 5 33 22" stroke="white" strokeWidth="3" />
                <circle cx="20" cy="6" r="4" fill="#E9A23B" />
              </svg>
              Bhasha<span>Bridge</span>
            </Link>
            <div className="hidden md:flex gap-9">
              <Link href="/#how">How it works</Link>
              <Link href="/#support">Learning tools</Link>
              <a href="/learn/resume">Resume</a>
              <Help />
            </div>
            <Button asChild>
              <Link href="/learn">
                Start Learning <ArrowUpRight size={17} />
              </Link>
            </Button>
          </nav>
        </header>}
        <main id="main">{children}</main>
        {!restricted && <footer>
          <div className="wrap flex flex-wrap justify-between gap-4">
            <b>BhashaBridge</b>
            <Link href="/#how">How it works</Link>
            <Link href="/#support">Learning tools</Link>
            <Help />
          </div>
        </footer>}
      </body>
    </html>
  );
}
