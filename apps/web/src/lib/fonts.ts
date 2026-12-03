import { Noto_Sans, Noto_Sans_Tamil } from "next/font/google";

// next/font downloads at build time and self-hosts: no runtime calls to Google.
export const notoSans = Noto_Sans({
  subsets: ["latin"],
  variable: "--font-noto-sans",
  display: "swap",
});

export const notoSansTamil = Noto_Sans_Tamil({
  subsets: ["tamil"],
  variable: "--font-noto-tamil",
  display: "swap",
});

export const fontVariables = `${notoSans.variable} ${notoSansTamil.variable}`;
