import type { Metadata, Viewport } from "next";
import { Fraunces, IBM_Plex_Mono, Inter } from "next/font/google";
import "./globals.css";

const fraunces = Fraunces({ subsets: ["latin"], axes: ["opsz"], variable: "--font-fraunces" });
const lettering = Fraunces({ subsets: ["latin"], style: "italic", axes: ["SOFT", "WONK", "opsz"], variable: "--font-lettering" });
const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const plex = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-plex" });

export const metadata: Metadata = {
  title: { default: "EduNest: where school and home share a nest", template: "%s · EduNest" },
  description:
    "An assistant that answers from a school's own notices and records, and shows teachers which students to check on.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#FFFFFF" },
    { media: "(prefers-color-scheme: dark)", color: "#0F1B21" },
  ],
};

// Runs before the page is drawn, so the wrong theme never flashes.
const theme = `try{var t=localStorage.getItem("theme")}catch(e){}
var d=document.documentElement;d.dataset.theme=t||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");
// The logo plays once in a visit.
try{var v=sessionStorage.getItem("visited")}catch(e){v=1}
d.dataset.visit=v?"again":"first";
try{sessionStorage.setItem("visited","1")}catch(e){}
setTimeout(function(){d.dataset.visit="again"},2500)`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      data-scroll-behavior="smooth"
      suppressHydrationWarning
      className={`${fraunces.variable} ${lettering.variable} ${inter.variable} ${plex.variable}`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: theme }} />
      </head>
      <body className="min-h-dvh antialiased">
        <a
          href="#main"
          className="sr-only z-50 bg-marigold px-4 py-2 font-medium text-navy focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
        >
          Skip to the main content
        </a>
        {children}
      </body>
    </html>
  );
}
