import React, { useState } from 'react';
import {
  Settings,
  Cloud,
  Key,
  Shield,
  ExternalLink,
  CheckCircle2,
  Copy,
  Info
} from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const handleCopy = (text: string, key: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1F293D] pb-5">
        <h1 className="text-2xl font-black text-white tracking-wide flex items-center space-x-2">
          <Settings className="w-6 h-6 text-[#E10600]" />
          <span>System Settings & Cloud Integration</span>
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Manage local runtime environments, external data providers, and Zoho Catalyst cloud deployment.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Zoho Catalyst AppSail & Cloud Integration */}
        <div className="lg:col-span-2 space-y-6">
          <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D] space-y-5">
            <div className="flex items-center justify-between border-b border-[#1F293D] pb-4">
              <div className="flex items-center space-x-3">
                <div className="p-2.5 rounded-xl bg-red-500/10 text-[#E10600]">
                  <Cloud className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-white text-sm">Zoho Catalyst Serverless Cloud</h3>
                  <p className="text-xs text-slate-400">Catalyst AppSail Python Inference Container & Serverless Functions</p>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-bold border border-emerald-500/30">
                CREDITS: ~$250 ACTIVE
              </span>
            </div>

            <div className="space-y-3 text-xs">
              <p className="text-slate-300 leading-relaxed">
                This project includes production-ready deployment manifests for <strong>Zoho Catalyst AppSail</strong> (FastAPI inference engine) and <strong>Catalyst Serverless Functions</strong>.
              </p>

              <div className="p-4 rounded-xl bg-[#0E121A] border border-[#1F293D] space-y-2">
                <div className="text-slate-400 font-mono text-[11px] uppercase font-bold">Catalyst Deployment Config Files:</div>
                <div className="font-mono text-slate-300 space-y-1">
                  <div>• <code className="text-emerald-400">catalyst.json</code> — Project AppSail routing & Functions mapping</div>
                  <div>• <code className="text-emerald-400">services/model-api/app-config.json</code> — AppSail container resource limits</div>
                  <div>• <code className="text-emerald-400">.env.example</code> — Environment secrets template</div>
                </div>
              </div>

              <div className="space-y-2 pt-2">
                <h4 className="font-bold text-white uppercase tracking-wider text-[11px]">Deploy with Zoho Catalyst CLI:</h4>
                <div className="flex items-center justify-between bg-[#0E121A] p-3 rounded-lg border border-[#1F293D] font-mono text-slate-200">
                  <span>catalyst deploy --only appsail</span>
                  <button
                    onClick={() => handleCopy('catalyst deploy --only appsail', 'deploy')}
                    className="p-1 hover:text-white text-slate-400 cursor-pointer"
                  >
                    {copiedKey === 'deploy' ? <CheckCircle2 className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* API Keys & External Source Credentials Matrix */}
          <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D] space-y-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center space-x-2">
              <Key className="w-4 h-4 text-amber-400" />
              <span>External API Credentials Assessment</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div className="p-3.5 rounded-xl bg-[#0E121A] border border-[#1F293D] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">OpenF1 REST Telemetry</div>
                  <div className="text-slate-400 text-[11px]">Sector timings, tyre stints, and intervals</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-mono font-bold text-[10px]">
                  FREE • NO KEY NEEDED
                </span>
              </div>

              <div className="p-3.5 rounded-xl bg-[#0E121A] border border-[#1F293D] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">Jolpica-F1 (Ergast Successor)</div>
                  <div className="text-slate-400 text-[11px]">Race results, qualifying, and official pitstops</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-mono font-bold text-[10px]">
                  FREE • NO KEY NEEDED
                </span>
              </div>

              <div className="p-3.5 rounded-xl bg-[#0E121A] border border-[#1F293D] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">Open-Meteo Historical Archive</div>
                  <div className="text-slate-400 text-[11px]">GPS coordinate track temperature & weather</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 font-mono font-bold text-[10px]">
                  FREE • NO KEY NEEDED
                </span>
              </div>

              <div className="p-3.5 rounded-xl bg-[#0E121A] border border-[#1F293D] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">FastF1 (Optional Authenticated Mirror)</div>
                  <div className="text-slate-400 text-[11px]">Direct Formula1.com timing account</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 font-mono font-bold text-[10px]">
                  OPTIONAL CREDENTIAL
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Local Server Environment Configuration */}
        <div className="space-y-6">
          <div className="p-6 rounded-2xl bg-[#121722] border border-[#1F293D] space-y-4">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center space-x-2">
              <Shield className="w-4 h-4 text-emerald-400" />
              <span>Local Service Settings</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1 font-mono text-[11px]">FastAPI Backend Host & Port</label>
                <input
                  type="text"
                  readOnly
                  value="http://127.0.0.1:8000"
                  className="w-full bg-[#0E121A] border border-[#1F293D] text-slate-300 font-mono rounded-lg px-3 py-2 text-xs outline-none"
                />
              </div>

              <div>
                <label className="text-slate-400 block mb-1 font-mono text-[11px]">Frontend Client Host & Port</label>
                <input
                  type="text"
                  readOnly
                  value="http://localhost:5173"
                  className="w-full bg-[#0E121A] border border-[#1F293D] text-slate-300 font-mono rounded-lg px-3 py-2 text-xs outline-none"
                />
              </div>

              <div>
                <label className="text-slate-400 block mb-1 font-mono text-[11px]">Local Parquet Data Directory</label>
                <input
                  type="text"
                  readOnly
                  value="./data/processed"
                  className="w-full bg-[#0E121A] border border-[#1F293D] text-slate-300 font-mono rounded-lg px-3 py-2 text-xs outline-none"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
