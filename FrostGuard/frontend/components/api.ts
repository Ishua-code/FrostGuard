export type Risk = "low" | "caution" | "high";
export type Mode = {status:string;mode:"local"|"aws";storage:string;engine_version:string};
export type Indicator = {id:string;label:string;contribution:number;explanation:string;type:string};
export type ScanResult = {score:number;risk:Risk;categories:string[];indicators:Indicator[];actions:string[];limitations:string[];engine_version:string;url_count:number};
export type Campaign = {fingerprint:string;category:string;first_seen:string;last_seen:string;report_count:number;average_risk:number;high_risk_reports:number;verification:string};
export type Stats = {total_scans:number;high_risk:number;community_reports:number;risk_distribution:Record<Risk,number>;categories:Record<string,number>};
export async function api<T>(endpoint:string, body?:{content:string;input_type:string}):Promise<T>{
  const resp=await fetch("/api/frost/"+endpoint,{method:body?"POST":"GET",headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined,cache:"no-store"});
  const data=await resp.json();
  if(!resp.ok)throw new Error(data.error||"Request failed. Please retry.");
  return data;
}
export function prettyRisk(score:number){return score>=55?"High risk":score>=25?"Use caution":"Low risk";}
export const fmtDate=(value:string)=>new Date(value).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"short"});
