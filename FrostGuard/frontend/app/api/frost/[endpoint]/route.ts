import { NextRequest, NextResponse } from "next/server";
export const dynamic = "force-dynamic";
const GETS = new Set(["health","stats","campaigns"]);
const POSTS = new Set(["analyze","report"]);
async function forward(req: NextRequest, ctx: {params: Promise<{endpoint:string}>}, method: string) {
  const {endpoint} = await ctx.params;
  if (!(method === "GET" ? GETS : POSTS).has(endpoint)) return NextResponse.json({error:"Endpoint not found."},{status:404});
  let body: string | undefined;
  if (method === "POST") {
    const declared = Number(req.headers.get("content-length") || 0);
    if (declared > 24000) return NextResponse.json({error:"Request exceeds size limit."},{status:413});
    const reader = req.body?.getReader();
    if (!reader) return NextResponse.json({error:"Missing input."},{status:400});
    const decoder = new TextDecoder(); let size = 0; body = "";
    while (true) {
      const {done,value} = await reader.read(); if(done) break;
      size += value.byteLength;
      if(size>24000){await reader.cancel();return NextResponse.json({error:"Request exceeds size limit."},{status:413});}
      body += decoder.decode(value,{stream:true});
    }
    body += decoder.decode();
  }
  const base = (process.env.FROSTGUARD_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
  try {
    const upstream = await fetch(base + "/" + endpoint, { method, headers:{"Content-Type":"application/json"},body,cache:"no-store",signal:AbortSignal.timeout(12000)});
    const payload = await upstream.json();
    return NextResponse.json(payload,{status:upstream.status,headers:{"Cache-Control":"no-store"}});
  } catch { return NextResponse.json({error:"The analysis service is offline. Start the local API or check AWS configuration."},{status:503}); }
}
export async function GET(req:NextRequest,ctx:{params:Promise<{endpoint:string}>}){return forward(req,ctx,"GET");}
export async function POST(req:NextRequest,ctx:{params:Promise<{endpoint:string}>}){return forward(req,ctx,"POST");}
