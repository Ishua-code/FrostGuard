import type { Metadata } from "next";
import "./globals.css";
import {Shell} from "@/components/shell";
export const metadata: Metadata={title:"FrostGuard | Festive Threat Intelligence",description:"Explainable festive scam protection for messages, links, and QR codes."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body><Shell>{children}</Shell></body></html>}
