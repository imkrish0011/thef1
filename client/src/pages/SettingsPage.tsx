import React, { useState, useEffect } from 'react';
import {
  Settings,
  Cloud,
  Key,
  Shield,
  CheckCircle2,
  Copy,
  Info,
  Server,
  RefreshCw,
  AlertCircle
} from 'lucide-react';
import { getApiBase, setApiBase, testQuickMLPrediction } from '../api';

export const SettingsPage: React.FC = () => {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [apiUrl, setApiUrl] = useState<string>('');
  const [testStatus, setTestStatus] = useState<'idle' | 'testing' | 'success' | 'failed'>('idle');
  const [testMsg, setTestMsg] = useState<string>('');
  const [quickMLResult, setQuickMLResult] = useState<any>(null);
  const [quickMLTesting, setQuickMLTesting] = useState<boolean>(false);

  useEffect(() => {
    setApiUrl(getApiBase());
  }, []);

  const handleTestQuickML = async () => {
    setQuickMLTesting(true);
    try {
      const res = await testQuickMLPrediction({
        driver: 'VER',
        team: 'Red Bull Racing',
        compound: 'MEDIUM',
        tyre_life: 15,
        lap_number: 22,
        track_status: '1',
        clean_pace_rolling: 92.4,
        reg_era: 'ground_effect_18in'
      });
      setQuickMLResult(res);
    } catch (e: any) {
      setQuickMLResult({ status: 'error', message: e.message || 'QuickML call failed' });
    } finally {
      setQuickMLTesting(false);
    }
  };

  const handleCopy = (text: string, key: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const handleSaveApi = async () => {
    setTestStatus('testing');
    const target = apiUrl.trim().replace(/\/+$/, '') || '/api';
    try {
      const controller = new AbortController();
      const tid = setTimeout(() => controller.abort(), 4000);
      const res = await fetch(`${target}/health`, { signal: controller.signal }).finally(() => clearTimeout(tid));
      if (res.ok) {
        setApiBase(target);
        setTestStatus('success');
        setTestMsg('Connected successfully to Python FastAPI Backend!');
      } else {
        setTestStatus('failed');
        setTestMsg(`Server returned HTTP ${res.status}. Falling back to Browser Physics Engine.`);
      }
    } catch {
      setTestStatus('failed');
      setTestMsg(`Unable to reach ${target}. Browser-side physics engine active automatically.`);
    }
    setTimeout(() => setTestStatus('idle'), 4000);
  };

  const handleResetApi = () => {
    setApiBase('');
    setApiUrl('');
    setTestStatus('idle');
    setTestMsg('Reset to default backend configuration.');
    setTimeout(() => setTestMsg(''), 3000);
  };

  return (
    <div className="space-y-6 animate-fadeIn pb-12">
      {/* Header */}
      <div className="border-b border-[#1C212A] pb-5">
        <h1 className="font-display font-black text-2xl sm:text-3xl text-white uppercase italic tracking-wide flex items-center space-x-2.5">
          <Settings className="w-6 h-6 text-[#E10600]" />
          <span>System Settings & Cloud Integration</span>
        </h1>
        <p className="text-xs text-[#858B95] mt-1 font-normal">
          Manage local runtime environments, external telemetry providers, and Zoho Catalyst cloud deployment.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Zoho Catalyst AppSail & Cloud Integration */}
        <div className="lg:col-span-2 space-y-6">
          {/* Backend API Connection & Configuration */}
          <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-5 shadow-2xl">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1C212A] pb-4">
              <div className="flex items-center space-x-3">
                <div className="p-2.5 rounded-2xl bg-blue-500/10 text-blue-400 border border-blue-500/20">
                  <Server className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-display font-bold text-base text-white uppercase italic">
                    Backend Inference Engine Endpoint
                  </h3>
                  <p className="text-xs text-[#858B95]">Configure connection to local FastAPI backend or deployed Zoho Catalyst AppSail container</p>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full bg-[#08090B] text-[#858B95] text-[10px] font-mono border border-[#222630] self-start sm:self-auto">
                ACTIVE: {apiUrl || '/api'}
              </span>
            </div>

            <div className="space-y-3">
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  type="text"
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                  placeholder="e.g. /api or http://localhost:8000/api or https://appsail-url/api"
                  className="flex-1 bg-[#08090B] border border-[#222630] rounded-2xl px-4 py-2.5 text-xs text-white placeholder-[#5E646E] font-mono focus:outline-none focus:border-[#E10600]"
                />
                <button
                  onClick={handleSaveApi}
                  disabled={testStatus === 'testing'}
                  className="px-6 py-2.5 rounded-full bg-[#E10600] hover:bg-[#FF1801] text-white text-xs font-bold font-mono uppercase tracking-wider transition flex items-center justify-center space-x-1.5 cursor-pointer disabled:opacity-50 shadow-md shadow-red-950/40"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${testStatus === 'testing' ? 'animate-spin' : ''}`} />
                  <span>Test & Save</span>
                </button>
                <button
                  onClick={handleResetApi}
                  className="px-4 py-2.5 rounded-full bg-[#1A1D24] hover:bg-[#252A34] text-[#858B95] hover:text-white text-xs font-mono uppercase tracking-wider transition border border-[#2A2F3D] cursor-pointer"
                  title="Clear custom override and restore default backend target"
                >
                  Reset
                </button>
              </div>

              {testMsg && (
                <div className={`p-3.5 rounded-2xl border text-xs flex items-center space-x-2 font-mono ${testStatus === 'success' ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300' : 'bg-amber-500/10 border-amber-500/30 text-amber-300'}`}>
                  {testStatus === 'success' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
                  <span>{testMsg}</span>
                </div>
              )}

              <p className="text-[11px] text-[#858B95] leading-relaxed">
                If the backend server is offline or not yet deployed to AppSail, the client automatically runs its high-precision browser-side physics simulation engine so all tools remain 100% interactive.
              </p>
            </div>
          </div>

          <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-5 shadow-2xl">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1C212A] pb-4">
              <div className="flex items-center space-x-3">
                <div className="p-2.5 rounded-2xl bg-red-500/10 text-[#E10600] border border-red-500/20">
                  <Cloud className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-display font-bold text-base text-white uppercase italic">
                    Zoho Catalyst Serverless Cloud
                  </h3>
                  <p className="text-xs text-[#858B95]">Catalyst AppSail Python Inference Container & Serverless Functions</p>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full bg-blue-500/10 text-blue-400 text-[10px] font-mono font-bold border border-blue-500/30 self-start sm:self-auto">
                TIER: ENVIRONMENT MANAGED
              </span>
            </div>

            <div className="space-y-3 text-xs">
              <p className="text-[#858B95] leading-relaxed">
                This project includes production-ready deployment manifests for <strong>Zoho Catalyst AppSail</strong> (FastAPI inference engine) and <strong>Catalyst Serverless Functions</strong>.
              </p>

              <div className="p-4 rounded-2xl bg-[#08090B] border border-[#222630] space-y-2">
                <div className="text-[#858B95] font-mono text-[10px] uppercase font-bold tracking-wider">Catalyst Deployment Config Files:</div>
                <div className="font-mono text-[#D4D3CE] space-y-1">
                  <div>• <code className="text-emerald-400">catalyst.json</code> — Project AppSail routing & Functions mapping</div>
                  <div>• <code className="text-emerald-400">services/model-api/app-config.json</code> — AppSail container resource limits</div>
                  <div>• <code className="text-emerald-400">.env.example</code> — Environment secrets template</div>
                </div>
              </div>

              <div className="space-y-2 pt-2">
                <h4 className="font-bold text-white uppercase tracking-wider text-[11px] font-mono">Deploy with Zoho Catalyst CLI:</h4>
                <div className="flex items-center justify-between bg-[#08090B] p-3 rounded-2xl border border-[#222630] font-mono text-slate-200">
                  <span>catalyst deploy --only appsail</span>
                  <button
                    onClick={() => handleCopy('catalyst deploy --only appsail', 'deploy')}
                    className="p-1 hover:text-white text-[#858B95] cursor-pointer"
                  >
                    {copiedKey === 'deploy' ? <CheckCircle2 className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Zoho Catalyst QuickML Active Cloud Endpoint */}
          <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1C212A] pb-3">
              <div className="flex items-center space-x-3">
                <div className="p-2.5 rounded-2xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
                  <Cloud className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-display font-bold text-base text-white uppercase italic">
                    Zoho Catalyst QuickML Model Endpoint
                  </h3>
                  <p className="text-xs text-[#858B95]">Cloud AutoML Pipeline (Project ID: 81667000000064002)</p>
                </div>
              </div>
              {(quickMLResult?.source === 'catalyst_quickml' || quickMLResult?.source === 'zoho_catalyst_quickml') && quickMLResult?.status === 'success' ? (
                <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-bold border border-emerald-500/30 font-mono">
                  LIVE • VERIFIED
                </span>
              ) : quickMLResult?.status === 'fallback_active' || quickMLResult?.source === 'local_champion_model_fallback' ? (
                <span className="px-3 py-1 rounded-full bg-amber-500/10 text-amber-400 text-xs font-bold border border-amber-500/30 font-mono">
                  FALLBACK • LOCAL ML
                </span>
              ) : quickMLResult?.status === 'UNAVAILABLE' ? (
                <span className="px-3 py-1 rounded-full bg-red-500/10 text-red-400 text-xs font-bold border border-red-500/30 font-mono">
                  STATUS: UNAVAILABLE
                </span>
              ) : (
                <span className="px-3 py-1 rounded-full bg-[#08090B] text-[#858B95] text-xs font-bold border border-[#222630] font-mono">
                  STATUS: REQUIRES RUNTIME CHECK
                </span>
              )}
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-[#858B95] text-[10px] font-mono block mb-1 uppercase tracking-wider">QuickML Prediction Endpoint URL:</label>
                <div className="flex items-center justify-between bg-[#08090B] p-2.5 rounded-2xl border border-[#222630] font-mono text-slate-300 text-[11px]">
                  <span className="truncate mr-2">https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict</span>
                  <button
                    onClick={() => handleCopy('https://api.catalyst.zoho.in/quickml/v1/project/81667000000064002/endpoints/predict', 'qml_url')}
                    className="p-1 hover:text-white text-[#858B95] cursor-pointer shrink-0"
                  >
                    {copiedKey === 'qml_url' ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  </button>
                </div>
              </div>

              <div>
                <label className="text-[#858B95] text-[10px] font-mono block mb-1 uppercase tracking-wider">X-QUICKML-ENDPOINT-KEY:</label>
                <div className="flex items-center justify-between bg-[#08090B] p-2.5 rounded-2xl border border-[#222630] font-mono text-slate-300 text-[11px]">
                  <span className="truncate mr-2 text-[#858B95] italic">Configured via AppSail Environment Variable: QUICKML_ENDPOINT_KEY</span>
                  <button
                    onClick={() => handleCopy('QUICKML_ENDPOINT_KEY', 'qml_key')}
                    className="p-1 hover:text-white text-[#858B95] cursor-pointer shrink-0"
                    title="Copy env var name"
                  >
                    {copiedKey === 'qml_key' ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  </button>
                </div>
              </div>

              <div className="pt-2">
                <button
                  onClick={handleTestQuickML}
                  disabled={quickMLTesting}
                  className="w-full px-5 py-3 rounded-full bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white font-bold text-xs transition flex items-center justify-center space-x-2 cursor-pointer shadow-lg shadow-purple-950/40 font-mono uppercase tracking-wider"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${quickMLTesting ? 'animate-spin' : ''}`} />
                  <span>{quickMLTesting ? 'TESTING QUICKML CLOUD INFERENCE...' : 'TEST LIVE QUICKML PREDICTION'}</span>
                </button>

                {quickMLResult && (
                  <div className="mt-3 p-4 rounded-2xl bg-[#08090B] border border-purple-500/40 text-xs font-mono space-y-1.5 animate-fadeIn">
                    <div className="flex justify-between items-center text-purple-300 font-bold">
                      <span>QUICKML CLOUD INFERENCE RESULT:</span>
                      <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/30">
                        {quickMLResult.status || 'OK'}
                      </span>
                    </div>
                    <div className="text-white">
                      Predicted Lap Time: <span className="text-emerald-400 font-black text-sm">{quickMLResult.predicted_lap_time_s}s</span>
                    </div>
                    <div className="text-[#858B95] text-[11px]">
                      Driver: {quickMLResult.driver} ({quickMLResult.team}) • Tyre: {quickMLResult.compound} {quickMLResult.confidence ? `• Confidence: ${quickMLResult.confidence}` : ''}
                    </div>
                    <div className="text-[#5E646E] text-[10px] truncate">
                      Cloud Endpoint: {quickMLResult.endpoint || 'https://api.catalyst.zoho.in/quickml/v1/...'}
                    </div>
                  </div>
                )}
              </div>

              <div className="p-3 rounded-2xl bg-[#08090B] border border-[#222630] text-[11px] text-[#858B95] leading-normal flex items-start space-x-2">
                <Info className="w-4 h-4 text-purple-400 shrink-0 mt-0.5" />
                <span>
                  Trained on authentic FIA dataset <code className="text-purple-300">f1_catalyst_training_data.csv</code> (53,087 clean green laps, 1,723 authentic stints). QuickML predictions require an active Zoho OAuth token header when calling outside the Catalyst Console.
                </span>
              </div>
            </div>
          </div>

          {/* API Keys & External Source Credentials Matrix */}
          <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <Key className="w-4 h-4 text-amber-400" />
              <span>External API Credentials Assessment</span>
            </h3>

            <div className="space-y-3 text-xs font-mono">
              <div className="p-3.5 rounded-2xl bg-[#08090B] border border-[#222630] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">OpenF1 REST Telemetry</div>
                  <div className="text-[#858B95] text-[11px] font-sans">Sector timings, tyre stints, and intervals</div>
                </div>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold text-[10px]">
                  FREE • NO KEY NEEDED
                </span>
              </div>

              <div className="p-3.5 rounded-2xl bg-[#08090B] border border-[#222630] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">Jolpica-F1 (Ergast Successor)</div>
                  <div className="text-[#858B95] text-[11px] font-sans">Race results, qualifying, and official pitstops</div>
                </div>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold text-[10px]">
                  FREE • NO KEY NEEDED
                </span>
              </div>

              <div className="p-3.5 rounded-2xl bg-[#08090B] border border-[#222630] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">Open-Meteo Historical Archive</div>
                  <div className="text-[#858B95] text-[11px] font-sans">GPS coordinate track temperature & weather</div>
                </div>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-bold text-[10px]">
                  FREE • NO KEY NEEDED
                </span>
              </div>

              <div className="p-3.5 rounded-2xl bg-[#08090B] border border-[#222630] flex items-center justify-between">
                <div>
                  <div className="font-bold text-white">FastF1 (Authenticated Mirror)</div>
                  <div className="text-[#858B95] text-[11px] font-sans">Direct Formula1.com timing account</div>
                </div>
                <span className="px-2.5 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20 font-bold text-[10px]">
                  OPTIONAL CREDENTIAL
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Local Server Environment Configuration */}
        <div className="space-y-6">
          <div className="p-6 sm:p-8 rounded-3xl bg-[#111318] border border-[#222630] space-y-4 shadow-2xl">
            <h3 className="font-display font-bold text-base text-white uppercase italic tracking-wider flex items-center space-x-2">
              <Shield className="w-4 h-4 text-emerald-400" />
              <span>Local Service Settings</span>
            </h3>

            <div className="space-y-3 text-xs font-mono">
              <div>
                <label className="text-[#858B95] block mb-1 text-[10px] uppercase">FastAPI Backend Host</label>
                <input
                  type="text"
                  readOnly
                  value="http://127.0.0.1:8000"
                  className="w-full bg-[#08090B] border border-[#222630] text-[#D4D3CE] rounded-xl px-3 py-2 text-xs outline-none"
                />
              </div>

              <div>
                <label className="text-[#858B95] block mb-1 text-[10px] uppercase">Frontend Client Host</label>
                <input
                  type="text"
                  readOnly
                  value="http://localhost:5173"
                  className="w-full bg-[#08090B] border border-[#222630] text-[#D4D3CE] rounded-xl px-3 py-2 text-xs outline-none"
                />
              </div>

              <div>
                <label className="text-[#858B95] block mb-1 text-[10px] uppercase">Local Parquet Directory</label>
                <input
                  type="text"
                  readOnly
                  value="./data/processed"
                  className="w-full bg-[#08090B] border border-[#222630] text-[#D4D3CE] rounded-xl px-3 py-2 text-xs outline-none"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
