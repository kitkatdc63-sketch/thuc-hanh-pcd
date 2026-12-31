#!/usr/bin/env python3
"""Reproducible generator for EduQuiz - Thực Hành Pháp Chế Dược (single-file HTML).

Clones the canonical `duoc-lam-sang/index.html` template while preserving 100%
of EduQuiz invariants (plain Babel script, no will-change on .apple-press,
overflow-x-clip, ResizeObserver sticky header, compact floating sticky dual
timer pill, inline note drawer below answers, top-of-card nav, Matrix resets).

Reads:
  - questions_bank.json  (chapters + questions; editable & extensible!)
  - domain_content.json  (subject info, ranks, 8 law docs, 150% calculator, handbook)

Outputs:
  - index.html           (standalone single-file app with in-app Question Manager)
"""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = ROOT_DIR.parent
TEMPLATE_PATH = WORKSPACE_DIR / "duoc-lam-sang" / "index.html"
BANK_PATH = ROOT_DIR / "questions_bank.json"
DOMAIN_PATH = ROOT_DIR / "domain_content.json"
OUTPUT_PATH = ROOT_DIR / "index.html"


def replace_once(text: str, target: str, replacement: str, label: str) -> str:
    count = text.count(target)
    if count != 1:
        raise RuntimeError(f"[{label}] Expected exactly 1 match, found {count}.")
    return text.replace(target, replacement, 1)


def replace_all_exact(text: str, target: str, replacement: str, min_count: int, label: str) -> str:
    count = text.count(target)
    if count < min_count:
        raise RuntimeError(f"[{label}] Expected >= {min_count} matches, found {count}.")
    return text.replace(target, replacement)


def replace_block(text: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    start_idx = text.find(start_marker)
    if start_idx == -1:
        raise RuntimeError(f"[{label}] Start marker not found: {start_marker!r}")
    end_idx = text.find(end_marker, start_idx)
    if end_idx == -1:
        raise RuntimeError(f"[{label}] End marker not found: {end_marker!r}")
    return text[:start_idx] + replacement + text[end_idx:]


def js_json(obj: object, indent: int | None = None) -> str:
    if indent is None:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(obj, ensure_ascii=False, indent=indent)


def build_ranks_js(ranks: list[dict]) -> str:
    lines = ["    // --- 6. GAMIFICATION RANKS ---", "    const RANKS = ["]
    for i, r in enumerate(ranks):
        max_exp = "Infinity" if r.get("maxExp") is None else str(r["maxExp"])
        comma = "," if i < len(ranks) - 1 else ""
        lines.append(
            "      { "
            f"level: {r['level']}, "
            f"name: {js_json(r['name'])}, "
            f"shortName: {js_json(r['shortName'])}, "
            f"icon: {js_json(r['icon'])}, "
            f"minExp: {r['minExp']}, "
            f"maxExp: {max_exp}"
            " }" + comma
        )
    lines.append("    ];\n\n")
    return "\n".join(lines)


def build_law_reference_modal_js() -> str:
    return """    // --- 7. THỰC HÀNH PHÁP CHẾ DƯỢC LAW REFERENCE & BASIC PURCHASE CALCULATOR MODAL ---
    const LawReferenceModal = ({ isOpen, onClose, onFilterQuestions, rawQuestions, chapters }) => {
      const [activeSection, setActiveSection] = useState('law'); // 'law' | 'calc'
      const [activeDocId, setActiveDocId] = useState(LAW_REFERENCE_GROUPS[0]?.id || 'tt_26_2025');
      const [lawSearch, setLawSearch] = useState('');
      const [chapterFilter, setChapterFilter] = useState('all');

      // Interactive Basic Purchase Calculator (Mục 3 Bài 3 — Tai_lieu_on_thi_Phap_che_Duoc.docx)
      const [demandVal, setDemandVal] = useState('14400');
      const [safetyVal, setSafetyVal] = useState('0');
      const [usableVal, setUsableVal] = useState('2000');
      const [incomingVal, setIncomingVal] = useState('1500');

      const filteredDocs = useMemo(() => {
        const q = lawSearch.trim().toLowerCase();
        return LAW_REFERENCE_GROUPS.filter(g => {
          if (chapterFilter !== 'all' && g.chapterId !== Number(chapterFilter)) return false;
          if (!q) return true;
          const haystack = [
            g.docCode || '',
            g.name || '',
            g.badge || '',
            ...(g.keywords || []),
            ...(g.items || []).map(it => `${it.label} ${it.value} ${it.note}`)
          ].join(' ').toLowerCase();
          return haystack.includes(q);
        });
      }, [lawSearch, chapterFilter]);

      const activeDoc = useMemo(() => {
        return filteredDocs.find(g => g.id === activeDocId) || filteredDocs[0] || LAW_REFERENCE_GROUPS[0];
      }, [filteredDocs, activeDocId]);

      const relatedCount = useMemo(() => {
        if (!activeDoc) return 0;
        const kwMatched = rawQuestions.filter(q => {
          const text = getQuestionSearchText(q);
          return (activeDoc.keywords || []).some(kw => text.includes(kw));
        });
        if (kwMatched.length > 0) return kwMatched.length;
        return activeDoc.chapterId ? rawQuestions.filter(q => q.chapter === activeDoc.chapterId).length : 0;
      }, [activeDoc, rawQuestions]);

      const purchaseCalc = useMemo(() => {
        const demand = parseFloat(String(demandVal).replace(/,/g, '.'));
        const safety = parseFloat(String(safetyVal).replace(/,/g, '.'));
        const usable = parseFloat(String(usableVal).replace(/,/g, '.'));
        const incoming = parseFloat(String(incomingVal).replace(/,/g, '.'));
        if (![demand, safety, usable, incoming].every(Number.isFinite) || demand < 0 || safety < 0 || usable < 0 || incoming < 0) return null;
        const result = demand + safety - usable - incoming;
        return { demand, safety, usable, incoming, result, isNegative: result <= 0 };
      }, [demandVal, safetyVal, usableVal, incomingVal]);

      if (!isOpen) return null;

      return (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-md">
          <div className="apple-card rounded-[28px] p-5 sm:p-7 max-w-4xl w-full max-h-[92vh] overflow-y-auto relative shadow-2xl">
            <div className="flex items-center justify-between pb-4 border-b border-black/[0.06] dark:border-white/[0.08]">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 rounded-2xl bg-[#007AFF]/15 text-[#007AFF] flex items-center justify-center text-xl flex-shrink-0">
                  ⚖️
                </div>
                <div className="min-w-0">
                  <h3 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2 flex-wrap">
                    <span>Tra Cứu Văn Bản Bài 3 & Máy Tính Dự Trù</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-black/[0.05] dark:bg-white/[0.1] text-slate-600 dark:text-slate-300">
                      Phím W
                    </span>
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Bám sát Tai_lieu_on_thi_Phap_che_Duoc.docx (mốc ≤ 31/12/2025) • BY KIETTRAN-D4A
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="w-8 h-8 rounded-full bg-black/[0.06] dark:bg-white/[0.1] hover:bg-black/[0.12] text-slate-700 dark:text-slate-300 flex items-center justify-center text-sm font-bold apple-press flex-shrink-0"
              >
                ✕
              </button>
            </div>

            <div className="mt-4 flex p-1 rounded-2xl bg-black/[0.05] dark:bg-white/[0.08] gap-1">
              <button
                id="law-ref-tab-docs"
                type="button"
                onClick={() => { SoundFX.tick(); setActiveSection('law'); }}
                className={`flex-1 py-2 px-3 rounded-xl text-xs font-bold transition-all apple-press ${
                  activeSection === 'law'
                    ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                📜 Tra cứu {LAW_REFERENCE_GROUPS.length} Văn bản Pháp luật
              </button>
              <button
                id="law-ref-tab-calc"
                type="button"
                onClick={() => { SoundFX.tick(); setActiveSection('calc'); }}
                className={`flex-1 py-2 px-3 rounded-xl text-xs font-bold transition-all apple-press ${
                  activeSection === 'calc'
                    ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                🧮 Máy tính Dự trù Lượng cần mua
              </button>
            </div>

            {activeSection === 'law' ? (
              <div className="mt-4 space-y-4">
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    id="law-ref-search"
                    type="text"
                    value={lawSearch}
                    onChange={e => setLawSearch(e.target.value)}
                    placeholder="Tìm nhanh: 22/2011, 21/2013, 23/2011, 26/2025, 44/2018, 20/2017, 163/2025..."
                    className="flex-1 px-4 py-2.5 rounded-2xl border border-black/[0.08] dark:border-white/[0.12] bg-white dark:bg-[#1C1C1E] text-xs focus:outline-none focus:ring-2 focus:ring-[#007AFF]"
                  />
                  <select
                    aria-label="Lọc theo chương"
                    value={chapterFilter}
                    onChange={e => setChapterFilter(e.target.value)}
                    className="px-3.5 py-2.5 rounded-2xl border border-black/[0.08] dark:border-white/[0.12] bg-white dark:bg-[#1C1C1E] text-xs font-semibold"
                  >
                    <option value="all">Tất cả chương ({LAW_REFERENCE_GROUPS.length} VB)</option>
                    {chapters.map(c => (
                      <option key={c.id} value={String(c.id)}>{c.short}</option>
                    ))}
                  </select>
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {filteredDocs.map(g => (
                    <button
                      key={g.id}
                      type="button"
                      onClick={() => { SoundFX.tick(); setActiveDocId(g.id); }}
                      className={`px-3 py-1.5 rounded-full text-xs font-semibold apple-press transition ${
                        activeDoc?.id === g.id
                          ? 'bg-[#007AFF] text-white shadow-sm'
                          : 'bg-black/[0.04] dark:bg-white/[0.08] text-slate-600 dark:text-slate-300 hover:bg-black/[0.08]'
                      }`}
                    >
                      {g.badge}
                    </button>
                  ))}
                </div>

                {activeDoc ? (
                  <div className="space-y-3">
                    <div className="p-3.5 rounded-2xl bg-blue-500/[0.06] dark:bg-blue-500/[0.12] border border-blue-500/20">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="px-2 py-0.5 rounded-md font-mono font-bold text-[11px] bg-[#007AFF] text-white">
                          {activeDoc.docCode}
                        </span>
                        <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-black/[0.06] dark:bg-white/[0.1] text-slate-700 dark:text-slate-200">
                          Mục {activeDoc.chapterId}
                        </span>
                      </div>
                      <h4 className="text-sm font-bold text-slate-900 dark:text-white mt-1.5">
                        {activeDoc.name}
                      </h4>
                    </div>

                    <div className="space-y-2.5">
                      {(activeDoc.items || []).map((item, idx) => (
                        <div key={idx} className="p-3.5 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03] border border-black/[0.06] dark:border-white/[0.08] text-xs space-y-1">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <strong className="text-slate-900 dark:text-white">{item.label}</strong>
                            <span className="px-2.5 py-0.5 rounded-full font-mono font-bold text-[11px] bg-[#007AFF]/10 text-[#007AFF] dark:text-[#3898FF]">
                              {item.value}
                            </span>
                          </div>
                          <p className="text-slate-600 dark:text-slate-300 leading-relaxed text-[11px]">{item.note}</p>
                        </div>
                      ))}
                    </div>

                    <button
                      type="button"
                      onClick={() => onFilterQuestions(activeDoc)}
                      className="w-full py-3 px-4 rounded-2xl bg-[#007AFF] hover:bg-[#0062cc] text-white font-bold text-xs shadow-md apple-press flex items-center justify-center gap-2"
                    >
                      <span>🎯</span>
                      <span>Luyện tập ngay câu hỏi nhóm {activeDoc.badge} ({relatedCount} câu)</span>
                    </button>
                  </div>
                ) : (
                  <div className="p-6 text-center text-xs text-slate-500 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03]">
                    Không tìm thấy văn bản phù hợp từ khóa "{lawSearch}".
                  </div>
                )}
              </div>
            ) : (
              <div className="mt-4 space-y-4">
                <div className="p-3.5 rounded-2xl bg-blue-500/[0.07] dark:bg-blue-500/[0.12] border border-blue-500/20 text-xs font-mono text-slate-800 dark:text-slate-100">
                  {PURCHASE_CALC_RULES.formulaText}
                </div>

                <div className="flex flex-wrap gap-1.5">
                  {(PURCHASE_CALC_RULES.presets || []).map((p, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => {
                        setDemandVal(String(p.demand));
                        setSafetyVal(String(p.safety));
                        setUsableVal(String(p.usable));
                        setIncomingVal(String(p.incoming));
                      }}
                      className="px-3 py-1.5 rounded-full text-[11px] font-semibold bg-black/[0.05] dark:bg-white/[0.08] hover:bg-black/[0.1] apple-press"
                    >
                      Mẫu: {p.label}
                    </button>
                  ))}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                  <div>
                    <label htmlFor="calc-demand-input" className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Nhu cầu dự kiến (+)
                    </label>
                    <input id="calc-demand-input" type="number" min="0" step="any" value={demandVal} onChange={e => setDemandVal(e.target.value)} className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono font-bold" />
                  </div>
                  <div>
                    <label htmlFor="calc-safety-input" className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Tồn kho an toàn (+)
                    </label>
                    <input id="calc-safety-input" type="number" min="0" step="any" value={safetyVal} onChange={e => setSafetyVal(e.target.value)} className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono font-bold" />
                  </div>
                  <div>
                    <label htmlFor="calc-usable-input" className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Tồn dùng được (−)
                    </label>
                    <input id="calc-usable-input" type="number" min="0" step="any" value={usableVal} onChange={e => setUsableVal(e.target.value)} className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono font-bold" />
                  </div>
                  <div>
                    <label htmlFor="calc-incoming-input" className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Hàng chắc chắn về (−)
                    </label>
                    <input id="calc-incoming-input" type="number" min="0" step="any" value={incomingVal} onChange={e => setIncomingVal(e.target.value)} className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono font-bold" />
                  </div>
                </div>

                {purchaseCalc ? (
                  <div
                    id="purchase-calc-result-badge"
                    className={`p-4 rounded-2xl border space-y-2 text-xs ${
                      purchaseCalc.isNegative
                        ? 'bg-amber-500/10 border-amber-500/35 text-amber-950 dark:text-amber-100'
                        : 'bg-emerald-500/10 border-emerald-500/35 text-emerald-950 dark:text-emerald-100'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-bold text-sm">
                        {purchaseCalc.isNegative ? 'ℹ️ Không cần mua thêm (kết quả ≤ 0)' : '✅ Lượng cần mua dự kiến'}
                      </span>
                      <span className={`px-3 py-1 rounded-full font-mono font-black text-base text-white ${purchaseCalc.isNegative ? 'bg-amber-600' : 'bg-emerald-600'}`}>
                        {new Intl.NumberFormat('vi-VN').format(purchaseCalc.result)} đv
                      </span>
                    </div>
                    <div className="text-[11px] font-mono opacity-90">
                      {purchaseCalc.demand} + {purchaseCalc.safety} − {purchaseCalc.usable} − {purchaseCalc.incoming} = {purchaseCalc.result}
                    </div>
                    <p className="text-[11px] opacity-90 leading-relaxed pt-1 border-t border-current/15">
                      {PURCHASE_CALC_RULES.note}
                    </p>
                  </div>
                ) : (
                  <div className="p-4 rounded-2xl bg-black/[0.03] dark:bg-white/[0.04] text-xs text-slate-500 text-center">
                    Vui lòng nhập các số không âm hợp lệ.
                  </div>
                )}
              </div>
            )}

            <div className="mt-5 pt-3 border-t border-black/[0.06] dark:border-white/[0.08] flex items-center justify-between text-[11px] text-slate-500 flex-wrap gap-2">
              <span>Tra cứu Thực Hành PCD • {LAW_REFERENCE_GROUPS.length} văn bản & Công thức dự trù Mục 3</span>
              <span className="font-semibold">BY KIETTRAN-D4A</span>
            </div>
          </div>
        </div>
      );
    };

"""


def build_handbook_modal_js() -> str:
    return """    // --- 8. LAW HANDBOOK & MNEMONICS MODAL ---
    const LawHandbookModal = ({
      isOpen,
      onClose,
      userMnemonics,
      onSaveCustom,
      onDeleteCustom,
      chapters,
      totalQuestionsCount
    }) => {
      const [search, setSearch] = useState('');
      const [activeCat, setActiveCat] = useState('all');
      const [isAdding, setIsAdding] = useState(false);
      const [title, setTitle] = useState('');
      const [cat, setCat] = useState('ch1');
      const [tags, setTags] = useState('');
      const [pointsText, setPointsText] = useState('');
      const [note, setNote] = useState('');

      const allItems = useMemo(() => [...HANDBOOK_ITEMS, ...(userMnemonics || [])], [userMnemonics]);
      const filtered = useMemo(() => {
        return allItems.filter(it => {
          const matchCat = activeCat === 'all' ? true : activeCat === 'personal' ? it.isCustom : it.category === activeCat;
          if (!matchCat) return false;
          if (!search.trim()) return true;
          const q = search.toLowerCase();
          return (it.title || '').toLowerCase().includes(q)
            || (it.points || []).join(' ').toLowerCase().includes(q)
            || (it.note || '').toLowerCase().includes(q)
            || (it.tags || []).some(t => t.toLowerCase().includes(q));
        });
      }, [allItems, activeCat, search]);

      if (!isOpen) return null;

      const handleCreate = () => {
        if (!title.trim() || !pointsText.trim()) {
          alert('Vui lòng nhập tiêu đề và nội dung ghi nhớ!');
          return;
        }
        onSaveCustom({
          id: 'custom-' + Date.now(),
          title: title.trim(),
          category: cat,
          categoryName: chapters.find(c => ('ch' + c.id) === cat)?.short || 'Cá nhân',
          tags: tags.split(',').map(s => s.trim().toLowerCase()).filter(Boolean),
          points: pointsText.split(/[\\r\\n]+/).map(s => s.trim()).filter(Boolean),
          note: note.trim(),
          isCustom: true
        });
        setTitle('');
        setTags('');
        setPointsText('');
        setNote('');
        setIsAdding(false);
      };

      return (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-md">
          <div className="apple-card rounded-[28px] p-5 sm:p-7 max-w-3xl w-full max-h-[92vh] overflow-y-auto relative shadow-2xl">
            <div className="flex items-center justify-between pb-4 border-b border-black/[0.06] dark:border-white/[0.08]">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-2xl bg-amber-500/15 text-amber-600 dark:text-amber-400 flex items-center justify-center text-xl">
                  📜
                </div>
                <div>
                  <h3 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2 flex-wrap">
                    <span>Sổ Tay Tóm Tắt Thực Hành PCD ({chapters.length} Phần)</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-black/[0.05] dark:bg-white/[0.1] text-slate-600 dark:text-slate-300">
                      Phím H
                    </span>
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Tổng hợp trọng tâm Bài 3 & bẫy thi mốc ≤ 31/12/2025 • BY KIETTRAN-D4A
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="w-8 h-8 rounded-full bg-black/[0.06] dark:bg-white/[0.1] hover:bg-black/[0.12] text-slate-700 dark:text-slate-300 flex items-center justify-center text-sm font-bold apple-press"
              >
                ✕
              </button>
            </div>

            <div className="py-4 space-y-3">
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  type="text"
                  value={search}
                  onChange={e => setSearch(e.target.value)}
                  placeholder="Tìm nhanh: 26/2025, 150%, 44/2018, 23/2011, 24 giờ, Turbezid..."
                  className="flex-1 px-4 py-2.5 rounded-2xl border border-black/[0.08] dark:border-white/[0.12] bg-white dark:bg-[#1C1C1E] text-xs focus:outline-none focus:ring-2 focus:ring-[#007AFF]"
                />
                <button
                  type="button"
                  onClick={() => setIsAdding(v => !v)}
                  className={`px-4 py-2.5 rounded-2xl text-xs font-bold apple-press ${isAdding ? 'bg-amber-500 text-white' : 'bg-black/[0.05] dark:bg-white/[0.08] text-slate-700 dark:text-slate-200'}`}
                >
                  {isAdding ? '✕ Đóng' : '✍️ Thêm mẹo cá nhân'}
                </button>
              </div>

              <div className="flex items-center gap-1.5 overflow-x-auto scrollbar-none pb-1">
                {[
                  { id: 'all', label: `Tất cả (${allItems.length})` },
                  ...chapters.map(c => ({ id: 'ch' + c.id, label: c.short })),
                  { id: 'personal', label: `Cá nhân (${userMnemonics?.length || 0})` }
                ].map(c => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => setActiveCat(c.id)}
                    className={`px-3 py-1 rounded-full text-xs font-semibold whitespace-nowrap apple-press ${
                      activeCat === c.id ? 'bg-amber-500 text-white' : 'bg-black/[0.04] dark:bg-white/[0.08] text-slate-600 dark:text-slate-300'
                    }`}
                  >
                    {c.label}
                  </button>
                ))}
              </div>
            </div>

            {isAdding && (
              <div className="mb-4 p-4 rounded-2xl bg-amber-500/[0.08] border border-amber-500/25 space-y-2.5 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <input type="text" value={title} onChange={e => setTitle(e.target.value)} placeholder="Tiêu đề mẹo nhớ..." className="p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                  <select value={cat} onChange={e => setCat(e.target.value)} className="p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30">
                    {chapters.map(c => (
                      <option key={c.id} value={'ch' + c.id}>{c.short}</option>
                    ))}
                  </select>
                </div>
                <input type="text" value={tags} onChange={e => setTags(e.target.value)} placeholder="Từ khóa liên kết câu hỏi (VD: 150%, đơn n, 24 giờ)..." className="w-full p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                <textarea rows="3" value={pointsText} onChange={e => setPointsText(e.target.value)} placeholder="Mỗi dòng một ý trọng tâm..." className="w-full p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                <input type="text" value={note} onChange={e => setNote(e.target.value)} placeholder="Lưu ý ôn thi thêm (tùy chọn)..." className="w-full p-2.5 rounded-xl bg-white dark:bg-[#1C1C1E] border border-amber-500/30" />
                <div className="flex justify-end gap-2">
                  <button type="button" onClick={() => setIsAdding(false)} className="px-3 py-1.5 rounded-xl text-slate-500">Hủy</button>
                  <button type="button" onClick={handleCreate} className="px-4 py-1.5 rounded-xl bg-amber-500 text-white font-bold">Lưu mẹo</button>
                </div>
              </div>
            )}

            <div className="space-y-3">
              {filtered.map(item => (
                <div key={item.id} className="p-4 rounded-2xl border border-amber-500/20 bg-amber-500/[0.04] dark:bg-amber-500/[0.08] space-y-2">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h4 className="text-sm font-bold text-slate-900 dark:text-white">{item.title}</h4>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/15 text-amber-800 dark:text-amber-300">
                        {item.categoryName}
                      </span>
                    </div>
                    {item.isCustom && (
                      <button type="button" onClick={() => onDeleteCustom(item.id)} className="px-2 py-0.5 rounded-lg bg-red-500/10 text-red-600 text-xs font-bold">
                        🗑️
                      </button>
                    )}
                  </div>
                  <ul className="space-y-1 text-xs text-slate-700 dark:text-slate-200 leading-relaxed list-disc pl-4">
                    {(item.points || []).map((pt, i) => <li key={i}>{pt}</li>)}
                  </ul>
                  {item.note && (
                    <p className="text-[11px] text-amber-900 dark:text-amber-200 bg-amber-500/10 px-3 py-2 rounded-xl">
                      <strong>💡 Lưu ý:</strong> {item.note}
                    </p>
                  )}
                </div>
              ))}
            </div>

            <div className="mt-5 pt-3 border-t border-black/[0.06] dark:border-white/[0.08] flex items-center justify-between text-[11px] text-slate-500">
              <span>Sổ tay Thực Hành PCD • {totalQuestionsCount} Câu Hỏi</span>
              <span className="font-semibold">BY KIETTRAN-D4A</span>
            </div>
          </div>
        </div>
      );
    };

"""


def build_question_manager_modal_js() -> str:
    return """    // --- 8.5. OPEN EXTENSIBILITY: QUESTION & CHAPTER MANAGER MODAL ("ĐƯỜNG MỞ") ---
    const QuestionManagerModal = ({
      isOpen,
      onClose,
      allChapters,
      allQuestions,
      customQuestions,
      customChapters,
      hiddenQuestionIds,
      onAddQuestion,
      onAddChapter,
      onImportBank,
      onDeleteCustomQuestion,
      onDeleteCustomChapter,
      onClearCustomQuestions,
      onRestoreHiddenQuestion,
      onRestoreAllHiddenQuestions,
      onOpenQuestionById
    }) => {
      const [activeTab, setActiveTab] = useState('add'); // 'add' | 'json' | 'manage'
      const [qType, setQType] = useState('mcq');
      const [chapterId, setChapterId] = useState(String(allChapters[0]?.id || 1));
      const [prompt, setPrompt] = useState('');
      const [category, setCategory] = useState('');
      const [explanation, setExplanation] = useState('');
      // MCQ
      const [opt0, setOpt0] = useState('');
      const [opt1, setOpt1] = useState('');
      const [opt2, setOpt2] = useState('');
      const [opt3, setOpt3] = useState('');
      const [correctIdx, setCorrectIdx] = useState(0);
      // Fill blank
      const [blanksText, setBlanksText] = useState('');
      const [fillHint, setFillHint] = useState('');
      // True/False
      const [tfLines, setTfLines] = useState('');
      // New chapter inline
      const [showNewChap, setShowNewChap] = useState(false);
      const [newChapShort, setNewChapShort] = useState('');
      const [newChapName, setNewChapName] = useState('');
      const [newChapQuota, setNewChapQuota] = useState('5');
      // Feedback & JSON
      const [statusMsg, setStatusMsg] = useState('');
      const [lastAddedId, setLastAddedId] = useState(null);
      const [jsonText, setJsonText] = useState('');

      useEffect(() => {
        if (!allChapters.some(c => String(c.id) === String(chapterId))) {
          setChapterId(String(allChapters[0]?.id || 1));
        }
      }, [allChapters, chapterId]);

      if (!isOpen) return null;

      const handleCreateChapter = () => {
        const s = newChapShort.trim();
        const n = newChapName.trim() || s;
        if (!s) {
          setStatusMsg('⚠️ Vui lòng nhập tên ngắn cho chương/bài mới.');
          return;
        }
        const created = onAddChapter({
          short: s,
          name: n,
          examQuota: Math.max(1, parseInt(newChapQuota, 10) || 5)
        });
        setChapterId(String(created.id));
        setNewChapShort('');
        setNewChapName('');
        setShowNewChap(false);
        setStatusMsg(`✅ Đã tạo chương mới: "${created.short}" (id=${created.id})`);
      };

      const handleSaveQuestion = () => {
        const cleanPrompt = prompt.trim();
        if (!cleanPrompt) {
          setStatusMsg('⚠️ Vui lòng nhập nội dung câu hỏi.');
          return;
        }
        const chNum = Number(chapterId) || 1;
        const chObj = allChapters.find(c => c.id === chNum);
        const chName = chObj ? chObj.name : `Chương ${chNum}`;
        const base = {
          type: qType,
          chapter: chNum,
          chapterName: chName,
          category: category.trim() || 'Câu hỏi tự bổ sung',
          difficulty: 'Tự thêm',
          sourcePage: 'Tự bổ sung',
          prompt: cleanPrompt,
          explanation: explanation.trim()
        };

        let newQ = null;
        if (qType === 'mcq') {
          const opts = [opt0.trim(), opt1.trim(), opt2.trim(), opt3.trim()];
          if (opts.some(o => !o)) {
            setStatusMsg('⚠️ Vui lòng nhập đủ 4 đáp án A, B, C, D.');
            return;
          }
          newQ = { ...base, options: opts, correct: Number(correctIdx) || 0 };
        } else if (qType === 'fill_blank') {
          const blanks = blanksText.split(/\\s*[;|]\\s*/).map(s => s.trim()).filter(Boolean);
          if (blanks.length === 0) {
            setStatusMsg('⚠️ Vui lòng nhập đáp án điền khuyết (nhiều ô ngăn cách bằng dấu ; ).');
            return;
          }
          newQ = {
            ...base,
            blanks,
            rawAnswer: '{' + blanks.join(' / ') + '}',
            hint: fillHint.trim() || (blanks.length > 1 ? `Nhập ${blanks.length} ô ngăn cách bằng dấu ;` : 'Nhập từ hoặc cụm từ còn thiếu')
          };
        } else if (qType === 'true_false_study') {
          const lines = tfLines.split(/[\\r\\n]+/).map(s => s.trim()).filter(Boolean);
          if (lines.length === 0) {
            setStatusMsg('⚠️ Nhập mỗi dòng 1 mệnh đề theo mẫu: D|Nội dung hoặc S|Nội dung.');
            return;
          }
          const statements = lines.map((ln, idx) => {
            const m = ln.match(/^([DdSsĐđ])\\s*[:|–-]\\s*(.+)$/);
            const isCorrect = m ? /^[DdĐđ]$/.test(m[1]) : true;
            const text = m ? m[2].trim() : ln;
            return { id: String.fromCharCode(97 + idx), text, isCorrect, note: '' };
          });
          newQ = { ...base, statements };
        } else {
          newQ = {
            ...base,
            options: ['Đã nắm vững nội dung thực hành', 'Cần ôn lại thêm']
          };
        }

        const saved = onAddQuestion(newQ);
        setLastAddedId(saved.id);
        setPrompt('');
        setCategory('');
        setExplanation('');
        setOpt0(''); setOpt1(''); setOpt2(''); setOpt3('');
        setCorrectIdx(0);
        setBlanksText(''); setFillHint(''); setTfLines('');
        setStatusMsg(`✅ Đã thêm câu #${saved.id} vào "${chObj?.short || ('Chương ' + chNum)}"!`);
      };

      const handleImportJson = () => {
        if (!jsonText.trim()) {
          setStatusMsg('⚠️ Vui lòng dán nội dung JSON hoặc chọn file .json.');
          return;
        }
        try {
          const parsed = JSON.parse(jsonText);
          const result = onImportBank(parsed);
          setStatusMsg(`✅ Đã nhập ${result.addedQuestions} câu hỏi và ${result.addedChapters} chương mới!`);
          setJsonText('');
        } catch (err) {
          setStatusMsg(`⚠️ Lỗi JSON: ${err.message}`);
        }
      };

      const handleFileImport = (e) => {
        const file = e.target.files?.[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (ev) => {
          try {
            const parsed = JSON.parse(ev.target.result);
            const result = onImportBank(parsed);
            setStatusMsg(`✅ Đã nhập file "${file.name}": +${result.addedQuestions} câu hỏi, +${result.addedChapters} chương.`);
          } catch (err) {
            setStatusMsg(`⚠️ File JSON lỗi: ${err.message}`);
          }
        };
        reader.readAsText(file);
        e.target.value = '';
      };

      const downloadJson = (dataObj, filename) => {
        const blob = new Blob([JSON.stringify(dataObj, null, 2)], { type: 'application/json;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      };

      const sampleJson = {
        chapters: [{ id: 7, short: 'Bài 4: Thuốc Độc', name: 'Bài 4: Quản lý thuốc độc & mỹ phẩm', examQuota: 5 }],
        questions: [{
          type: 'mcq',
          chapter: 7,
          category: 'Ví dụ mở rộng',
          prompt: 'Câu hỏi mẫu để bạn chỉnh sửa và nhập hàng loạt:',
          options: ['Đáp án A', 'Đáp án B', 'Đáp án C', 'Đáp án D'],
          correct: 0,
          explanation: 'Giải thích căn cứ pháp lý...'
        }]
      };

      return (
        <div id="question-manager-modal" className="fixed inset-0 z-[60] flex items-center justify-center p-3 sm:p-5 bg-black/60 backdrop-blur-md">
          <div className="apple-card rounded-[28px] p-5 sm:p-6 max-w-3xl w-full max-h-[92vh] overflow-y-auto relative shadow-2xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-black/[0.06] dark:border-white/[0.08]">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 rounded-2xl bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-xl flex-shrink-0">
                  ➕
                </div>
                <div className="min-w-0">
                  <h3 className="text-base sm:text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2 flex-wrap">
                    <span>Bổ Sung & Quản Lý Câu Hỏi</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-black/[0.05] dark:bg-white/[0.1] text-slate-600 dark:text-slate-300">
                      Phím Q
                    </span>
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Tổng: <strong>{allQuestions.length}</strong> câu ({BASE_RAW_QUESTIONS.length} gốc + <strong>{customQuestions.length}</strong> tự thêm) • <strong>{allChapters.length}</strong> chương
                  </p>
                </div>
              </div>
              <button
                type="button"
                id="qbank-close-btn"
                onClick={onClose}
                className="w-8 h-8 rounded-full bg-black/[0.06] dark:bg-white/[0.1] hover:bg-black/[0.12] flex items-center justify-center text-sm font-bold apple-press flex-shrink-0"
              >
                ✕
              </button>
            </div>

            <div className="flex p-1 rounded-2xl bg-black/[0.05] dark:bg-white/[0.08] gap-1 text-xs font-bold">
              <button
                type="button"
                id="qbank-tab-add"
                onClick={() => { setActiveTab('add'); setStatusMsg(''); }}
                className={`flex-1 py-2 px-2.5 rounded-xl apple-press ${activeTab === 'add' ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm' : 'text-slate-600 dark:text-slate-300'}`}
              >
                ✍️ Thêm câu lẻ
              </button>
              <button
                type="button"
                id="qbank-tab-json"
                onClick={() => { setActiveTab('json'); setStatusMsg(''); }}
                className={`flex-1 py-2 px-2.5 rounded-xl apple-press ${activeTab === 'json' ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm' : 'text-slate-600 dark:text-slate-300'}`}
              >
                📥 Nhập / Xuất JSON
              </button>
              <button
                type="button"
                id="qbank-tab-manage"
                onClick={() => { setActiveTab('manage'); setStatusMsg(''); }}
                className={`flex-1 py-2 px-2.5 rounded-xl apple-press ${activeTab === 'manage' ? 'bg-white dark:bg-[#1C1C1E] text-[#007AFF] shadow-sm' : 'text-slate-600 dark:text-slate-300'}`}
              >
                📋 Quản lý ({customQuestions.length + (hiddenQuestionIds?.length || 0)})
              </button>
            </div>

            {statusMsg && (
              <div id="qbank-status-msg" className="p-3 rounded-2xl bg-blue-500/10 border border-blue-500/25 text-xs font-semibold flex flex-wrap items-center justify-between gap-2">
                <span>{statusMsg}</span>
                {lastAddedId && activeTab === 'add' && (
                  <button
                    type="button"
                    onClick={() => { onOpenQuestionById(lastAddedId); onClose(); }}
                    className="px-3 py-1 rounded-full bg-[#007AFF] text-white text-[11px] font-bold apple-press"
                  >
                    Mở câu vừa thêm →
                  </button>
                )}
              </div>
            )}

            {activeTab === 'add' && (
              <div className="space-y-3 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Dạng câu hỏi</label>
                    <select
                      id="qbank-type-select"
                      value={qType}
                      onChange={e => setQType(e.target.value)}
                      className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-semibold"
                    >
                      <option value="mcq">Trắc nghiệm 4 đáp án (MCQ)</option>
                      <option value="fill_blank">Điền khuyết (Fill-in-the-blank)</option>
                      <option value="true_false_study">Đúng / Sai nhiều mệnh đề</option>
                      <option value="study">Thẻ tự học / Vấn đáp / Tình huống</option>
                    </select>
                  </div>
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <label className="font-semibold text-slate-600 dark:text-slate-300">Thuộc chương / phần</label>
                      <button
                        type="button"
                        id="qbank-new-chapter-btn"
                        onClick={() => setShowNewChap(v => !v)}
                        className="text-[11px] font-bold text-[#007AFF] hover:underline"
                      >
                        {showNewChap ? '✕ Hủy' : '+ Tạo chương mới'}
                      </button>
                    </div>
                    <select
                      id="qbank-chapter-select"
                      value={chapterId}
                      onChange={e => setChapterId(e.target.value)}
                      className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-semibold"
                    >
                      {allChapters.map(c => (
                        <option key={c.id} value={String(c.id)}>{c.short} ({c.count})</option>
                      ))}
                    </select>
                  </div>
                </div>

                {showNewChap && (
                  <div className="p-3 rounded-2xl bg-emerald-500/[0.08] border border-emerald-500/25 space-y-2">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <input
                        id="qbank-new-chap-short"
                        type="text"
                        value={newChapShort}
                        onChange={e => setNewChapShort(e.target.value)}
                        placeholder="Tên ngắn (VD: Bài 4: Thuốc Độc)"
                        className="p-2 rounded-xl border border-emerald-500/30 bg-white dark:bg-[#1C1C1E]"
                      />
                      <input
                        id="qbank-new-chap-name"
                        type="text"
                        value={newChapName}
                        onChange={e => setNewChapName(e.target.value)}
                        placeholder="Tên đầy đủ (tùy chọn)"
                        className="p-2 rounded-xl border border-emerald-500/30 bg-white dark:bg-[#1C1C1E]"
                      />
                      <div className="flex gap-1.5">
                        <input
                          type="number"
                          min="1"
                          value={newChapQuota}
                          onChange={e => setNewChapQuota(e.target.value)}
                          placeholder="Quota"
                          className="w-16 p-2 rounded-xl border border-emerald-500/30 bg-white dark:bg-[#1C1C1E] font-mono"
                        />
                        <button
                          type="button"
                          id="qbank-create-chap-confirm-btn"
                          onClick={handleCreateChapter}
                          className="flex-1 px-3 py-2 rounded-xl bg-emerald-600 text-white font-bold apple-press"
                        >
                          Lưu chương
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                <div>
                  <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Nội dung câu hỏi *</label>
                  <textarea
                    id="qbank-prompt-input"
                    rows="3"
                    value={prompt}
                    onChange={e => setPrompt(e.target.value)}
                    placeholder={qType === 'fill_blank' ? 'Dùng …… cho chỗ trống. VD: Thuốc dư nội trú trả trong …… giờ.' : 'Nhập câu hỏi...'}
                    className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E]"
                  />
                </div>

                {qType === 'mcq' && (
                  <div className="space-y-2">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {[
                        { label: 'A', val: opt0, set: setOpt0, id: 'qbank-opt-0' },
                        { label: 'B', val: opt1, set: setOpt1, id: 'qbank-opt-1' },
                        { label: 'C', val: opt2, set: setOpt2, id: 'qbank-opt-2' },
                        { label: 'D', val: opt3, set: setOpt3, id: 'qbank-opt-3' }
                      ].map((o, idx) => (
                        <div key={o.label} className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => setCorrectIdx(idx)}
                            title="Chọn làm đáp án đúng"
                            className={`w-7 h-7 rounded-lg font-bold flex-shrink-0 ${correctIdx === idx ? 'bg-emerald-600 text-white' : 'bg-black/[0.06] dark:bg-white/[0.1]'}`}
                          >
                            {o.label}
                          </button>
                          <input
                            id={o.id}
                            type="text"
                            value={o.val}
                            onChange={e => o.set(e.target.value)}
                            placeholder={`Đáp án ${o.label}`}
                            className="flex-1 p-2 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E]"
                          />
                        </div>
                      ))}
                    </div>
                    <p className="text-[11px] text-slate-500">Bấm chữ <strong>A/B/C/D</strong> bên trái để đánh dấu đáp án đúng (đang chọn: <strong>{['A','B','C','D'][correctIdx]}</strong>).</p>
                  </div>
                )}

                {qType === 'fill_blank' && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    <input
                      id="qbank-blanks-input"
                      type="text"
                      value={blanksText}
                      onChange={e => setBlanksText(e.target.value)}
                      placeholder="Đáp án đúng (ngăn cách bằng dấu ; )"
                      className="p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E]"
                    />
                    <input
                      type="text"
                      value={fillHint}
                      onChange={e => setFillHint(e.target.value)}
                      placeholder="Gợi ý (tùy chọn)"
                      className="p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E]"
                    />
                  </div>
                )}

                {qType === 'true_false_study' && (
                  <textarea
                    rows="4"
                    value={tfLines}
                    onChange={e => setTfLines(e.target.value)}
                    placeholder={'Mỗi dòng 1 mệnh đề:\\nD|Nhận định đúng...\\nS|Nhận định sai...'}
                    className="w-full p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono text-[11px]"
                  />
                )}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <input
                    type="text"
                    value={category}
                    onChange={e => setCategory(e.target.value)}
                    placeholder="Căn cứ pháp lý / Nhãn (VD: TT 26/2025)"
                    className="p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E]"
                  />
                  <input
                    id="qbank-explanation-input"
                    type="text"
                    value={explanation}
                    onChange={e => setExplanation(e.target.value)}
                    placeholder="Giải thích đáp án (khuyến nghị)"
                    className="p-2.5 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E]"
                  />
                </div>

                <div className="flex justify-end pt-1">
                  <button
                    type="button"
                    id="qbank-save-question-btn"
                    onClick={handleSaveQuestion}
                    className="px-5 py-2.5 rounded-full bg-[#007AFF] hover:bg-[#0062cc] text-white font-bold shadow-md apple-press"
                  >
                    ✓ Lưu câu hỏi vào ngân hàng
                  </button>
                </div>
              </div>
            )}

            {activeTab === 'json' && (
              <div className="space-y-3 text-xs">
                <div className="flex flex-wrap gap-2">
                  <label className="px-3.5 py-2 rounded-xl bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 font-bold cursor-pointer apple-press">
                    📂 Chọn file .json để nhập
                    <input type="file" accept=".json" onChange={handleFileImport} className="hidden" />
                  </label>
                  <button
                    type="button"
                    onClick={() => { navigator.clipboard?.writeText(JSON.stringify(sampleJson, null, 2)); setStatusMsg('📋 Đã chép mẫu JSON chuẩn!'); }}
                    className="px-3.5 py-2 rounded-xl bg-black/[0.06] dark:bg-white/[0.1] font-semibold apple-press"
                  >
                    📋 Copy mẫu JSON
                  </button>
                  <button
                    type="button"
                    id="qbank-export-all-btn"
                    onClick={() => downloadJson({ subjectCode: SUBJECT_CODE, version: 1, chapters: allChapters, questions: allQuestions }, 'questions_bank.json')}
                    className="px-3.5 py-2 rounded-xl bg-[#007AFF] text-white font-bold apple-press"
                  >
                    ⬇️ Xuất toàn bộ questions_bank.json
                  </button>
                  <button
                    type="button"
                    id="qbank-export-custom-btn"
                    onClick={() => downloadJson({ subjectCode: SUBJECT_CODE, version: 1, chapters: customChapters, questions: customQuestions }, 'custom_questions_thpcd.json')}
                    className="px-3.5 py-2 rounded-xl bg-black/[0.06] dark:bg-white/[0.1] font-semibold apple-press"
                  >
                    ⬇️ Xuất câu tự thêm ({customQuestions.length})
                  </button>
                </div>
                <textarea
                  id="qbank-json-input"
                  rows="7"
                  value={jsonText}
                  onChange={e => setJsonText(e.target.value)}
                  placeholder='Dán JSON dạng { "chapters": [...], "questions": [...] } hoặc mảng [ {...} ] vào đây...'
                  className="w-full p-3 rounded-xl border border-black/10 dark:border-white/10 bg-white dark:bg-[#1C1C1E] font-mono text-[11px]"
                />
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <span className="text-[11px] text-slate-500">Mẹo: Xuất <code>questions_bank.json</code> rồi chạy <code>python build_thpcd_web.py</code> để đóng gói cố định vào web.</span>
                  <button
                    type="button"
                    id="qbank-import-json-btn"
                    onClick={handleImportJson}
                    className="px-4 py-2 rounded-full bg-[#007AFF] text-white font-bold apple-press"
                  >
                    📥 Nhập JSON ngay
                  </button>
                </div>
              </div>
            )}

            {activeTab === 'manage' && (
              <div className="space-y-3 text-xs">
                {customChapters.length > 0 && (
                  <div className="space-y-1.5">
                    <h4 className="font-bold text-slate-700 dark:text-slate-200">Chương/Phần tự tạo ({customChapters.length})</h4>
                    <div className="flex flex-wrap gap-1.5">
                      {customChapters.map(c => (
                        <div key={c.id} className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/25">
                          <span className="font-semibold">{c.short} (id={c.id})</span>
                          <button type="button" onClick={() => onDeleteCustomChapter(c.id)} className="text-rose-600 font-bold">✕</button>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-center justify-between">
                  <h4 className="font-bold text-slate-700 dark:text-slate-200">Câu hỏi tự bổ sung ({customQuestions.length})</h4>
                  {customQuestions.length > 0 && (
                    <button
                      type="button"
                      id="qbank-clear-custom-btn"
                      onClick={() => { if (window.confirm('Xóa toàn bộ câu hỏi tự thêm? (Không ảnh hưởng câu hỏi gốc)')) onClearCustomQuestions(); }}
                      className="px-3 py-1 rounded-full bg-rose-500/15 text-rose-600 font-bold"
                    >
                      🗑️ Xóa tất cả câu tự thêm
                    </button>
                  )}
                </div>

                {customQuestions.length === 0 ? (
                  <div className="p-6 text-center text-slate-500 rounded-2xl bg-black/[0.02] dark:bg-white/[0.03]">
                    Chưa có câu hỏi tự thêm nào. Chuyển sang tab <strong>Thêm câu lẻ</strong> hoặc <strong>Nhập / Xuất JSON</strong> để bổ sung.
                  </div>
                ) : (
                  <div className="space-y-2 max-h-[340px] overflow-y-auto pr-1">
                    {customQuestions.map(q => (
                      <div key={q.id} className="p-3 rounded-2xl border border-black/[0.08] dark:border-white/[0.1] bg-black/[0.02] dark:bg-white/[0.03] flex items-start justify-between gap-2">
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-1.5 flex-wrap mb-1">
                            <span className="px-2 py-0.5 rounded-full bg-[#007AFF]/10 text-[#007AFF] font-mono font-bold text-[10px]">#{q.id}</span>
                            <span className="px-2 py-0.5 rounded-full bg-black/[0.06] dark:bg-white/[0.1] text-[10px] font-semibold">{q.type}</span>
                            <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 text-[10px] font-semibold">Chương {q.chapter}</span>
                          </div>
                          <p className="text-slate-800 dark:text-slate-100 line-clamp-2">{q.prompt}</p>
                        </div>
                        <div className="flex items-center gap-1 flex-shrink-0">
                          <button
                            type="button"
                            onClick={() => { onOpenQuestionById(q.id); onClose(); }}
                            className="px-2.5 py-1 rounded-lg bg-[#007AFF]/15 text-[#007AFF] font-bold"
                          >
                            Xem
                          </button>
                          <button
                            type="button"
                            data-delete-custom-q={q.id}
                            onClick={() => onDeleteCustomQuestion(q.id)}
                            className="px-2.5 py-1 rounded-lg bg-rose-500/15 text-rose-600 font-bold"
                          >
                            🗑️
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
                {hiddenQuestionIds && hiddenQuestionIds.length > 0 && (
                  <div className="space-y-2 pt-2 border-t border-black/[0.06] dark:border-white/[0.08]">
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <h4 className="font-bold text-rose-600 dark:text-rose-400">🗑️ Câu đã xóa/ẩn ({hiddenQuestionIds.length})</h4>
                      <button
                        type="button"
                        id="qbank-restore-all-hidden-btn"
                        onClick={onRestoreAllHiddenQuestions}
                        className="px-3 py-1 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 font-bold"
                      >
                        ↺ Khôi phục tất cả
                      </button>
                    </div>
                    <div className="space-y-1.5 max-h-[220px] overflow-y-auto pr-1">
                      {hiddenQuestionIds.map(hid => {
                        const baseQ = BASE_RAW_QUESTIONS.find(b => Number(b.id) === Number(hid));
                        return (
                          <div key={hid} className="p-2.5 rounded-2xl border border-rose-500/20 bg-rose-500/[0.05] flex items-center justify-between gap-2">
                            <div className="min-w-0 flex-1">
                              <span className="px-2 py-0.5 rounded-full bg-rose-500/15 text-rose-600 dark:text-rose-400 font-mono font-bold text-[10px] mr-1.5">#{hid}</span>
                              <span className="text-slate-700 dark:text-slate-200 line-clamp-1">{baseQ ? baseQ.prompt : 'Câu hỏi đã ẩn'}</span>
                            </div>
                            <button
                              type="button"
                              data-restore-hidden-q={hid}
                              onClick={() => onRestoreHiddenQuestion(hid)}
                              className="px-2.5 py-1 rounded-lg bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 font-bold flex-shrink-0"
                            >
                              ↺ Khôi phục
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      );
    };

"""


def main() -> None:
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    domain = json.loads(DOMAIN_PATH.read_text(encoding="utf-8"))

    chapter_meta = bank["chapters"]
    raw_questions = bank["questions"]
    ranks = domain["ranks"]
    ref_tool = domain["referenceTool"]
    handbook_items = domain["handbookItems"]

    # 1. Head title & favicon
    html = replace_once(
        html,
        "<title>EduQuiz - Ôn Thi Dược Lâm Sàng | BY KIETTRAN-D4A</title>",
        f"<title>{domain['subject']['title']}</title>",
        "title",
    )
    html = replace_once(
        html,
        "<text y='.9em' font-size='90'>🩺</text>",
        "<text y='.9em' font-size='90'>⚖️</text>",
        "favicon",
    )

    # 2. Scoped Storage Keys + SUBJECT_CODE + getUserSyncKey + open-bank keys
    sk_block = """    // --- 0. SCOPED STORAGE KEYS (ISOLATED FOR THỰC HÀNH PHÁP CHẾ DƯỢC) ---
    const SUBJECT_CODE = 'thpcd';
    const SK = {
      currentIndex: 'eduquiz_thpcd_current_index',
      practiceQId: 'eduquiz_thpcd_practice_qid',
      practiceAnswers: 'eduquiz_thpcd_practice_answers',
      flagged: 'eduquiz_thpcd_flagged',
      notes: 'eduquiz_thpcd_local_notes',
      blankInputs: 'eduquiz_thpcd_blank_inputs',
      tfSelections: 'eduquiz_thpcd_tf_selections',
      tfSubmitted: 'eduquiz_thpcd_tf_submitted',
      matchingPairs: 'eduquiz_thpcd_matching_pairs',
      orderingOrders: 'eduquiz_thpcd_ordering_orders',
      orderingSubmitted: 'eduquiz_thpcd_ordering_submitted',
      leitnerBoxes: 'eduquiz_thpcd_leitner_boxes',
      gamification: 'eduquiz_thpcd_gamification',
      timerSettings: 'eduquiz_thpcd_timer_settings',
      syncKey: 'eduquiz_thpcd_sync_key',
      cloudObjPrefix: 'eduquiz_thpcd_cloud_obj_id_',
      customWebUrl: 'eduquiz_thpcd_custom_web_url',
      userMnemonics: 'eduquiz_thpcd_user_mnemonics',
      darkMode: 'eduquiz_thpcd_dark_mode',
      muted: 'eduquiz_thpcd_muted',
      autoReveal: 'eduquiz_thpcd_auto_reveal',
      customQuestions: 'eduquiz_thpcd_custom_questions',
      customChapters: 'eduquiz_thpcd_custom_chapters',
      hiddenQuestionIds: 'eduquiz_thpcd_hidden_question_ids'
    };

    const getUserSyncKey = (user) => {
      if (!user || !user.id) return '';
      return `${SUBJECT_CODE}:${String(user.id).toLowerCase()}`;
    };

"""
    html = replace_block(
        html,
        "    // --- 0. SCOPED STORAGE KEYS (ISOLATED FOR DƯỢC LÂM SÀNG) ---",
        "    // --- 1. WEB AUDIO API SOUND SYNTHESIZER ---",
        sk_block,
        "SK block",
    )

    # 3. BASE_CHAPTER_META, LAW_REFERENCE_GROUPS, PURCHASE_CALC_RULES, HANDBOOK_ITEMS, BASE_RAW_QUESTIONS + merge helpers
    data_block = (
        "    // --- 2. CANONICAL CHAPTER METADATA & THỰC HÀNH PHÁP CHẾ DƯỢC DATA ---\n"
        f"    const BASE_CHAPTER_META = {js_json(chapter_meta, indent=2)};\n\n"
        f"    const LAW_REFERENCE_GROUPS = {js_json(ref_tool['LAW_REFERENCE_GROUPS'], indent=2)};\n\n"
        f"    const PURCHASE_CALC_RULES = {js_json(ref_tool['purchaseCalcRules'], indent=2)};\n\n"
        f"    const HANDBOOK_ITEMS = {js_json(handbook_items, indent=2)};\n\n"
        f"    // --- 3. BASE QUESTION BANK ({len(raw_questions)} QUESTIONS — EXTENSIBLE VIA IN-APP MODAL OR questions_bank.json) ---\n"
        f"    const BASE_RAW_QUESTIONS = {js_json(raw_questions)};\n"
        "    const RAW_QUESTIONS = BASE_RAW_QUESTIONS;\n"
        "    const CHAPTER_META = BASE_CHAPTER_META;\n\n"
        "    function mergeQuestionBanks(baseQs, customQs, hiddenIds = []) {\n"
        "      const hiddenSet = new Set((hiddenIds || []).map(Number));\n"
        "      const byId = new Map();\n"
        "      (baseQs || []).forEach(q => { if (!hiddenSet.has(Number(q.id))) byId.set(Number(q.id), q); });\n"
        "      (customQs || []).forEach(q => {\n"
        "        if (q && q.id !== undefined && q.prompt && !hiddenSet.has(Number(q.id))) {\n"
        "          byId.set(Number(q.id), { ...q, id: Number(q.id), isCustom: true });\n"
        "        }\n"
        "      });\n"
        "      return Array.from(byId.values()).sort((a, b) => a.id - b.id);\n"
        "    }\n\n"
        "    function mergeChapterMetas(baseChs, customChs, mergedQs) {\n"
        "      const byId = new Map();\n"
        "      (baseChs || []).forEach(c => byId.set(Number(c.id), { ...c, id: Number(c.id), count: 0 }));\n"
        "      (customChs || []).forEach(c => {\n"
        "        if (c && c.id !== undefined && (c.short || c.name)) {\n"
        "          byId.set(Number(c.id), { ...c, id: Number(c.id), short: c.short || c.name, name: c.name || c.short, examQuota: Number(c.examQuota) || 5, isCustom: true, count: 0 });\n"
        "        }\n"
        "      });\n"
        "      (mergedQs || []).forEach(q => {\n"
        "        const cid = Number(q.chapter) || 1;\n"
        "        if (!byId.has(cid)) {\n"
        "          byId.set(cid, { id: cid, short: `Chương ${cid}`, name: q.chapterName || `Chương ${cid}`, examQuota: 5, isCustom: true, count: 0 });\n"
        "        }\n"
        "        byId.get(cid).count += 1;\n"
        "      });\n"
        "      return Array.from(byId.values()).sort((a, b) => a.id - b.id);\n"
        "    }\n\n"
    )
    html = replace_block(
        html,
        "    // --- 2. CANONICAL CHAPTER METADATA & CLINICAL PHARMACY REFERENCE DATA ---",
        "    // --- 4. CORE HELPER FUNCTIONS (SHARED ACROSS PRACTICE, EXAM, SPACED, MATRIX) ---",
        data_block,
        "data block",
    )

    # 4. Upgrade NUMBER_WORD_EQUIV, singleBlankMatch & gradeFillBlank (supports blankAlts + safe delimiters for dates/commas)
    html = replace_once(
        html,
        """    const NUMBER_WORD_EQUIV = {
      'một': '1',
      '1': 'một',
      'ba': '3',
      '3': 'ba'
    };""",
        """    const NUMBER_WORD_EQUIV = {
      'không': '0', '0': 'không', '00': '0',
      'một': '1', '1': 'một', '01': '1',
      'hai': '2', '2': 'hai', '02': '2',
      'ba': '3', '3': 'ba', '03': '3',
      'bốn': '4', '4': 'bốn', '04': '4',
      'năm': '5', '5': 'năm', '05': '5',
      'sáu': '6', '6': 'sáu', '06': '6',
      'bảy': '7', 'bẩy': '7', '7': 'bảy', '07': '7',
      'tám': '8', '8': 'tám', '08': '8',
      'chín': '9', '9': 'chín', '09': '9',
      'mười': '10', '10': 'mười',
      'mười hai': '12', '12': 'mười hai',
      'mười lăm': '15', '15': 'mười lăm',
      'hai mươi': '20', '20': 'hai mươi',
      'hai mươi tư': '24', '24': 'hai mươi tư',
      'ba mươi': '30', '30': 'ba mươi'
    };""",
        "NUMBER_WORD_EQUIV",
    )
    html = replace_once(
        html,
        """      const rawTarget = String(targetPart || '').normalize('NFC').replace(/^\\{+|\\}+$/g, '').trim().toLowerCase();
      if (NUMBER_WORD_EQUIV[rawTarget] && normalizeBlankSegment(NUMBER_WORD_EQUIV[rawTarget]) === u) return true;
      return false;
    }

    // Strict segment-by-segment fill_blank grader (NO fuzzy substring matching!)
    function gradeFillBlank(inputVal, q) {
      if (!q || !q.blanks || q.blanks.length === 0) return false;
      const rawInput = String(inputVal || '').normalize('NFC').trim();
      if (!rawInput) return false;
      const stripped = rawInput.replace(/^\\{|\\}$/g, '').trim();
      if (q.blanks.length === 1) {
        return singleBlankMatch(stripped, q.blanks[0]);
      }
      const userParts = stripped.split(/[/,;\\\\]+/).map(s => s.trim()).filter(Boolean);
      if (userParts.length !== q.blanks.length) return false;
      return q.blanks.every((target, idx) => singleBlankMatch(userParts[idx], target));
    }""",
        """      const rawTarget = String(targetPart || '').normalize('NFC').replace(/^\\{+|\\}+$/g, '').trim().toLowerCase().replace(/\\s+/g, ' ');
      const rawUser = String(userPart || '').normalize('NFC').replace(/^\\{+|\\}+$/g, '').trim().toLowerCase().replace(/\\s+/g, ' ');
      const eqT = NUMBER_WORD_EQUIV[rawTarget];
      const eqU = NUMBER_WORD_EQUIV[rawUser];
      if (eqT && normalizeBlankSegment(eqT) === u) return true;
      if (eqU && normalizeBlankSegment(eqU) === t) return true;
      if (eqT && eqU && normalizeBlankSegment(eqT) === normalizeBlankSegment(eqU)) return true;
      return false;
    }

    function matchBlankAt(userPart, q, idx) {
      if (singleBlankMatch(userPart, q.blanks[idx])) return true;
      const alts = q.blankAlts && Array.isArray(q.blankAlts[idx]) ? q.blankAlts[idx] : [];
      return alts.some(alt => singleBlankMatch(userPart, alt));
    }

    // Strict segment-by-segment fill_blank grader (NO fuzzy substring matching!)
    // Tries safe delimiters first so answers with dates (25/07/2011) or commas (vay, mượn, đổi) grade cleanly.
    function gradeFillBlank(inputVal, q) {
      if (!q || !q.blanks || q.blanks.length === 0) return false;
      const rawInput = String(inputVal || '').normalize('NFC').trim();
      if (!rawInput) return false;
      const stripped = rawInput.replace(/^\\{|\\}$/g, '').trim();
      if (q.blanks.length === 1) {
        return matchBlankAt(stripped, q, 0);
      }
      const splitCandidates = [
        stripped.split(/[;|]+/),
        stripped.split(/\\s+\\/\\s+/),
        stripped.split(/[\\/]+/),
        stripped.split(/[,]+/),
        stripped.split(/[\\/,;\\\\]+/)
      ];
      const userParts = splitCandidates
        .map(parts => parts.map(s => s.trim()).filter(Boolean))
        .find(parts => parts.length === q.blanks.length);
      if (!userParts) return false;
      return q.blanks.every((_, idx) => matchBlankAt(userParts[idx], q, idx));
    }""",
        "gradeFillBlank + blankAlts",
    )

    # 5. IndexedDB & Cloud Sync Key Isolation
    html = replace_once(html, "dbName: 'EduQuizDLSNotesDB',", "dbName: 'EduQuizTHPCDNotesDB',", "IndexedDB name")
    html = replace_once(
        html,
        "    // --- SUPABASE CLOUD SYNC ENGINE ---",
        "    // --- SUPABASE CLOUD SYNC ENGINE (ISOLATED VIA thpcd:<uuid> SYNC KEY) ---",
        "Cloud Sync comment",
    )
    html = replace_once(
        html,
        """      normalizeKey(key) {
        if (!key || !key.trim()) return '';
        const trimmed = key.trim();
        const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed);
        return isUuid ? trimmed.toLowerCase() : trimmed.toUpperCase();
      },""",
        """      normalizeKey(key) {
        if (!key || !key.trim()) return '';
        const trimmed = key.trim();
        const isScopedUuid = /^[a-z0-9_-]+:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed);
        if (isScopedUuid) return trimmed.toLowerCase();
        const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed);
        if (isUuid) return `${SUBJECT_CODE}:${trimmed.toLowerCase()}`;
        return trimmed.toUpperCase();
      },""",
        "EduCloudSync.normalizeKey",
    )
    html = replace_once(html, "saved = 'DLS-' + Math.random()", "saved = 'THPCD-' + Math.random()", "getSyncKey prefix")
    html = replace_once(
        html,
        "            studentInfo: syncData?.studentInfo || null,\n"
        "            userMnemonics: syncData?.userMnemonics || null\n"
        "          };",
        "            studentInfo: syncData?.studentInfo || null,\n"
        "            userMnemonics: syncData?.userMnemonics || null,\n"
        "            customQuestions: syncData?.customQuestions || null,\n"
        "            customChapters: syncData?.customChapters || null,\n"
        "            hiddenQuestionIds: syncData?.hiddenQuestionIds || null\n"
        "          };",
        "EduCloudSync.push customQuestions/customChapters",
    )

    # 6. Ranks + Modals (LawReferenceModal, LawHandbookModal, QuestionManagerModal)
    html = replace_block(
        html,
        "    // --- 6. GAMIFICATION RANKS ---",
        "    function getRankInfo(exp) {",
        build_ranks_js(ranks),
        "RANKS block",
    )
    html = replace_block(
        html,
        "    // --- 7. CLINICAL LAB REFERENCE & COCKCROFT-GAULT MODAL ---",
        "    // --- 8. CLINICAL HANDBOOK & MNEMONICS MODAL ---",
        build_law_reference_modal_js(),
        "LawReferenceModal",
    )
    html = replace_block(
        html,
        "    // --- 8. CLINICAL HANDBOOK & MNEMONICS MODAL ---",
        "    // --- 9. APPLE CONTROL CENTER POPOVER MENU ---",
        build_handbook_modal_js() + build_question_manager_modal_js(),
        "LawHandbookModal + QuestionManagerModal",
    )

    # 7. ToolsPopoverMenu (+ open QBank button)
    html = replace_once(
        html,
        """      onOpenLabRef,
      onOpenHandbook,
      onOpenProfile,""",
        """      onOpenLabRef,
      onOpenHandbook,
      onOpenQBank,
      onOpenProfile,""",
        "ToolsPopoverMenu props",
    )
    html = replace_once(
        html,
        "<span>🩺</span> CHUYÊN MÔN DƯỢC LÂM SÀNG",
        "<span>⚖️</span> THỰC HÀNH PHÁP CHẾ DƯỢC",
        "Popover group header",
    )
    html = replace_once(
        html,
        """                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Xét nghiệm & Cockcroft-Gault
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím W
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Tính ClCR & tra cứu chỉ số chuẩn Bài 2
                </p>""",
        """                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Tra cứu Văn bản & Dự trù
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím W
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  8 VBQPPL & máy tính lượng cần mua Mục 3
                </p>""",
        "Popover W item",
    )
    html = replace_once(
        html,
        """                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Sổ tay Tương tác & ADR
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím H
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Tóm tắt 6 bài & mẹo nhớ tự soạn
                </p>
              </div>
            </button>""",
        """                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Sổ tay Bài 3 & Bẫy thi
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím H
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Tóm tắt 7 mục & mẹo nhớ cá nhân
                </p>
              </div>
            </button>

            <button
              id="tools-open-qbank-btn"
              onClick={onOpenQBank}
              className="w-full text-left p-2 rounded-xl hover:bg-black/[0.05] dark:hover:bg-white/[0.08] transition-colors flex items-center gap-3 group apple-press"
            >
              <div className="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center text-base flex-shrink-0">
                ➕
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate">
                    Bổ sung & Quản lý Câu hỏi
                  </span>
                  <kbd className="ml-1 text-[9px] font-mono px-1.5 py-0.5 rounded bg-black/[0.06] dark:bg-white/[0.1] text-slate-500 dark:text-slate-400">
                    Phím Q
                  </kbd>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400 truncate">
                  Thêm câu mới, tạo chương, nhập/xuất JSON
                </p>
              </div>
            </button>""",
        "Popover H + QBank items",
    )
    html = replace_once(html, "Hồ sơ Dược Sĩ & Thành tựu", "Hồ sơ Học tập & Thành tựu", "Popover profile label")
    html = replace_once(html, "Hệ thống Dược Lâm Sàng •", "Hệ thống Thực Hành PCD •", "Popover footer")

    # 8. AuthScreen copy
    html = replace_once(html, "// --- 9.5. DƯỢC LÂM SÀNG AUTH SCREEN", "// --- 9.5. THỰC HÀNH PHÁP CHẾ DƯỢC AUTH SCREEN", "AuthScreen comment")
    html = replace_once(html, "Hệ Thống Ôn Thi Trắc Nghiệm Dược Lâm Sàng Chuyên Sâu", "Hệ Thống Ôn Thi Thực Hành Pháp Chế Dược (Bài 3 & Đường Mở)", "AuthScreen subtitle")
    html = replace_once(html, "Câu Hỏi Chuẩn Y Khoa", "Câu Hỏi Chuẩn Pháp Chế", "AuthScreen question label")
    html = replace_all_exact(html, "EduQuiz - Dược Lâm Sàng", "EduQuiz - Thực Hành PCD", 3, "EduQuiz brand title")

    # 8b. Tailor sourcePage / note placeholder labels for legal citations (avoid "PDF tr. TT 26/2025")
    html = replace_once(html, "📄 PDF tr. {currentQ.sourcePage}", "⚖️ {currentQ.sourcePage}", "Card sourcePage pill")
    html = replace_once(html, "✓ Đối chiếu ngân hàng đề PDF gốc (Trang {currentQ.sourcePage}):", "✓ Căn cứ pháp lý ({currentQ.sourcePage}):", "MCQ sourcePage label")
    html = replace_once(html, "<span>Đáp án chuẩn trong tài liệu (tr. {currentQ.sourcePage}):</span>", "<span>Đáp án chuẩn ({currentQ.sourcePage}):</span>", "Fill sourcePage label")
    html = replace_once(html, "✓ Bảng ghép cặp chuẩn PDF (tr. {currentQ.sourcePage}):", "✓ Bảng ghép cặp chuẩn ({currentQ.sourcePage}):", "Matching sourcePage label")
    html = replace_once(html, "'📌 Thứ tự chuẩn theo tài liệu PDF (tr. ' + currentQ.sourcePage + '):'", "'📌 Thứ tự chuẩn (' + currentQ.sourcePage + '):'", "Ordering wrong header")
    html = replace_once(html, "✓ Thứ tự chuẩn PDF (tr. {currentQ.sourcePage}):", "✓ Thứ tự chuẩn ({currentQ.sourcePage}):", "Ordering sourcePage label")
    html = replace_once(html, "✓ Đáp án chuẩn từ tài liệu PDF (tr. {currentQ.sourcePage}):", "✓ Đáp án chuẩn ({currentQ.sourcePage}):", "Study sourcePage label")
    html = replace_once(html, "✓ Nội dung chính xác từ PDF gốc (Trang {currentQ.sourcePage}):", "✓ Căn cứ pháp lý ({currentQ.sourcePage}):", "Study verified sourcePage label")
    html = replace_once(html, "`Cảnh báo kiểm định nội dung gốc (PDF tr. ${currentQ.sourcePage})`", "`Cảnh báo kiểm định nội dung (${currentQ.sourcePage})`", "Audit warning sourcePage")
    html = replace_once(html, "`Lưu ý ôn thi — Khớp đáp án PDF gốc (PDF tr. ${currentQ.sourcePage})`", "`Lưu ý ôn thi (${currentQ.sourcePage})`", "Audit note sourcePage")
    html = replace_once(html, "placeholder=\"Ghi chú kiến thức lâm sàng, viết trực tiếp bằng Apple Pencil (Scribble) hoặc bấm Ctrl+V để dán ảnh...\"", "placeholder=\"Ghi chú kiến thức Pháp Chế Dược, viết trực tiếp bằng Apple Pencil (Scribble) hoặc bấm Ctrl+V để dán ảnh...\"", "Note textarea placeholder")
    html = replace_once(html, "title={`Câu gốc #${q.id} (PDF tr. ${q.sourcePage})${q.needsReview ? ' • [CẦN KIỂM TRA]' : ''}`}", "title={`Câu #${q.id} (${q.sourcePage})${q.needsReview ? ' • [CẦN KIỂM TRA]' : ''}`}", "Matrix tooltip sourcePage")

    # 9. Standalone localStorage keys outside SK (all 3 required + legacy session cleanup)
    html = replace_all_exact(html, "eduquiz_dls_infinite_pen_only", "eduquiz_thpcd_infinite_pen_only", 2, "standalone pen_only")
    html = replace_all_exact(html, "eduquiz_dls_infinite_paper_bg", "eduquiz_thpcd_infinite_paper_bg", 2, "standalone paper_bg")
    html = replace_all_exact(html, "eduquiz_dls_note_tab", "eduquiz_thpcd_note_tab", 2, "standalone note_tab")
    html = replace_all_exact(html, "eduquiz_dls_student_session", "eduquiz_thpcd_student_session", 2, "session cleanup")

    # 10. Open Extensibility State inside App (customQuestions, customChapters, allQuestions, allChapters, isQBankOpen)
    html = replace_once(
        html,
        "      // Separate question lists & indices per mode so switching modes NEVER clobbers another mode!\n"
        "      const [practiceQuestions, setPracticeQuestions] = useState(RAW_QUESTIONS);\n"
        "      const [practiceIndex, setPracticeIndex] = useState(() => {\n"
        "        if (initialQ && initialQ >= 1 && initialQ <= RAW_QUESTIONS.length) {\n"
        "          const found = RAW_QUESTIONS.findIndex(q => q.id === initialQ);\n"
        "          if (found !== -1) return found;\n"
        "        }\n"
        "        try {\n"
        "          const saved = localStorage.getItem(SK.currentIndex);\n"
        "          if (saved !== null) {\n"
        "            const parsed = parseInt(saved, 10);\n"
        "            if (!isNaN(parsed) && parsed >= 0 && parsed < RAW_QUESTIONS.length) return parsed;\n"
        "          }\n"
        "        } catch (e) {}\n"
        "        return 0;\n"
        "      });",
        "      // --- OPEN EXTENSIBILITY: USER-ADDED QUESTIONS & CHAPTERS ---\n"
        "      const [customQuestions, setCustomQuestions] = useState(() => {\n"
        "        try { const v = JSON.parse(localStorage.getItem(SK.customQuestions)); return Array.isArray(v) ? v : []; } catch (e) { return []; }\n"
        "      });\n"
        "      const [customChapters, setCustomChapters] = useState(() => {\n"
        "        try { const v = JSON.parse(localStorage.getItem(SK.customChapters)); return Array.isArray(v) ? v : []; } catch (e) { return []; }\n"
        "      });\n"
        "      const [hiddenQuestionIds, setHiddenQuestionIds] = useState(() => {\n"
        "        try { const v = JSON.parse(localStorage.getItem(SK.hiddenQuestionIds)); return Array.isArray(v) ? Array.from(new Set(v.map(Number).filter(Boolean))) : []; } catch (e) { return []; }\n"
        "      });\n"
        "      const [isQBankOpen, setIsQBankOpen] = useState(false);\n"
        "      const allQuestions = useMemo(() => mergeQuestionBanks(BASE_RAW_QUESTIONS, customQuestions, hiddenQuestionIds), [customQuestions, hiddenQuestionIds]);\n"
        "      const allChapters = useMemo(() => mergeChapterMetas(BASE_CHAPTER_META, customChapters, allQuestions), [customChapters, allQuestions]);\n"
        "      const initialMergedQs = useMemo(() => mergeQuestionBanks(BASE_RAW_QUESTIONS, customQuestions, hiddenQuestionIds), []);\n\n"
        "      // Separate question lists & indices per mode so switching modes NEVER clobbers another mode!\n"
        "      const [practiceQuestions, setPracticeQuestions] = useState(() => {\n"
        "        try {\n"
        "          const cq = JSON.parse(localStorage.getItem(SK.customQuestions));\n"
        "          const hi = JSON.parse(localStorage.getItem(SK.hiddenQuestionIds));\n"
        "          return mergeQuestionBanks(BASE_RAW_QUESTIONS, Array.isArray(cq) ? cq : [], Array.isArray(hi) ? hi : []);\n"
        "        } catch (e) { return BASE_RAW_QUESTIONS; }\n"
        "      });\n"
        "      const [practiceIndex, setPracticeIndex] = useState(() => {\n"
        "        if (initialQ && initialQ >= 1) {\n"
        "          const found = initialMergedQs.findIndex(q => q.id === initialQ);\n"
        "          if (found !== -1) return found;\n"
        "        }\n"
        "        try {\n"
        "          const saved = localStorage.getItem(SK.currentIndex);\n"
        "          if (saved !== null) {\n"
        "            const parsed = parseInt(saved, 10);\n"
        "            if (!isNaN(parsed) && parsed >= 0 && parsed < initialMergedQs.length) return parsed;\n"
        "          }\n"
        "        } catch (e) {}\n"
        "        return 0;\n"
        "      });",
        "App open-bank state init",
    )
    html = replace_once(
        html,
        "      const currentQ = activeQuestions[safeIndex] || RAW_QUESTIONS[0];",
        "      const currentQ = activeQuestions[safeIndex] || allQuestions[0];",
        "currentQ fallback",
    )

    # Persist customQuestions & customChapters when logged in
    html = replace_once(
        html,
        "      useEffect(() => {\n"
        "        if (!currentUser) return;\n"
        "        try { localStorage.setItem(SK.flagged, JSON.stringify(flagged)); } catch (e) {}\n"
        "      }, [flagged, currentUser]);",
        "      useEffect(() => {\n"
        "        if (!currentUser) return;\n"
        "        try { localStorage.setItem(SK.flagged, JSON.stringify(flagged)); } catch (e) {}\n"
        "      }, [flagged, currentUser]);\n\n"
        "      useEffect(() => {\n"
        "        if (!currentUser) return;\n"
        "        try { localStorage.setItem(SK.customQuestions, JSON.stringify(customQuestions)); } catch (e) {}\n"
        "      }, [customQuestions, currentUser]);\n\n"
        "      useEffect(() => {\n"
        "        if (!currentUser) return;\n"
        "        try { localStorage.setItem(SK.customChapters, JSON.stringify(customChapters)); } catch (e) {}\n"
        "      }, [customChapters, currentUser]);\n\n"
        "      useEffect(() => {\n"
        "        if (!currentUser) return;\n"
        "        try { localStorage.setItem(SK.hiddenQuestionIds, JSON.stringify(hiddenQuestionIds)); } catch (e) {}\n"
        "      }, [hiddenQuestionIds, currentUser]);",
        "persist custom bank effects",
    )

    # Pause per-question timer when QuestionManagerModal is open
    html = replace_once(
        html,
        "if (mode !== 'practice' || !timerConfig.questionEnabled || isQuestionTimerPaused || questionTimedOut || isTimerModalOpen) return;",
        "if (mode !== 'practice' || !timerConfig.questionEnabled || isQuestionTimerPaused || questionTimedOut || isTimerModalOpen || isQBankOpen) return;",
        "timer pause on qbank open guard",
    )
    html = replace_once(
        html,
        "}, [mode, timerConfig.questionEnabled, isQuestionTimerPaused, questionTimedOut, isTimerModalOpen, currentQ?.id, userAnswers]);",
        "}, [mode, timerConfig.questionEnabled, isQuestionTimerPaused, questionTimedOut, isTimerModalOpen, isQBankOpen, currentQ?.id, userAnswers]);",
        "timer pause on qbank open deps",
    )

    # 11. User Sync Key isolation in App
    html = replace_all_exact(
        html,
        """            currentUserRef.current = session.user;
            setCurrentUser(session.user);
            setSyncKey(session.user.id);
            EduCloudSync.setSyncKey(session.user.id);""",
        """            const scopedKey = getUserSyncKey(session.user);
            currentUserRef.current = session.user;
            setCurrentUser(session.user);
            setSyncKey(scopedKey);
            EduCloudSync.setSyncKey(scopedKey);""",
        2,
        "getSession and onAuthStateChange syncKey",
    )
    html = replace_once(
        html,
        "const pullKey = urlSync ? EduCloudSync.normalizeKey(urlSync) : currentUser.id;",
        "const pullKey = urlSync ? EduCloudSync.normalizeKey(urlSync) : getUserSyncKey(currentUser);",
        "hydrateAll pullKey",
    )
    html = replace_once(
        html,
        "await EduCloudSync.push(buildSyncPayload(), currentUser.id);",
        "await EduCloudSync.push(buildSyncPayload(), getUserSyncKey(currentUser));",
        "handleLogout push",
    )
    html = replace_once(
        html,
        """            onAuthSuccess={(user) => {
              currentUserRef.current = user;
              setCurrentUser(user);
              setSyncKey(user.id);
              EduCloudSync.setSyncKey(user.id);
            }}""",
        """            onAuthSuccess={(user) => {
              const scopedKey = getUserSyncKey(user);
              currentUserRef.current = user;
              setCurrentUser(user);
              setSyncKey(scopedKey);
              EduCloudSync.setSyncKey(scopedKey);
            }}""",
        "AuthScreen onAuthSuccess",
    )

    # 12. Wire customQuestions & customChapters into buildSyncPayload, hydrateAll, auto-sync, resetAllStudentMemoryState
    html = replace_once(
        html,
        "          studentInfo,\n          userMnemonics: userCustomMnemonics,\n          ...overrides",
        "          studentInfo,\n          userMnemonics: userCustomMnemonics,\n          customQuestions,\n          customChapters,\n          hiddenQuestionIds,\n          ...overrides",
        "buildSyncPayload custom bank",
    )
    html = replace_once(
        html,
        "              if (cloudData.currentIndex !== undefined && cloudData.currentIndex !== null) {",
        "              if (Array.isArray(cloudData.customChapters)) {\n"
        "                setCustomChapters(prev => {\n"
        "                  const byId = new Map();\n"
        "                  [...prev, ...cloudData.customChapters].forEach(c => { if (c && c.id !== undefined) byId.set(Number(c.id), c); });\n"
        "                  const merged = Array.from(byId.values()).sort((a, b) => a.id - b.id);\n"
        "                  try { localStorage.setItem(SK.customChapters, JSON.stringify(merged)); } catch (e) {}\n"
        "                  return merged;\n"
        "                });\n"
        "              }\n"
        "              if (Array.isArray(cloudData.hiddenQuestionIds)) {\n"
        "                setHiddenQuestionIds(prev => {\n"
        "                  const merged = Array.from(new Set([...prev, ...cloudData.hiddenQuestionIds].map(Number).filter(Boolean))).sort((a, b) => a - b);\n"
        "                  try { localStorage.setItem(SK.hiddenQuestionIds, JSON.stringify(merged)); } catch (e) {}\n"
        "                  setPracticeQuestions(curQs => curQs.filter(q => !merged.includes(Number(q.id))));\n"
        "                  return merged;\n"
        "                });\n"
        "              }\n"
        "              if (Array.isArray(cloudData.customQuestions)) {\n"
        "                setCustomQuestions(prev => {\n"
        "                  const byId = new Map();\n"
        "                  [...prev, ...cloudData.customQuestions].forEach(q => { if (q && q.id !== undefined) byId.set(Number(q.id), q); });\n"
        "                  const merged = Array.from(byId.values()).sort((a, b) => a.id - b.id);\n"
        "                  try { localStorage.setItem(SK.customQuestions, JSON.stringify(merged)); } catch (e) {}\n"
        "                  const latestHidden = Array.isArray(cloudData.hiddenQuestionIds) ? cloudData.hiddenQuestionIds : hiddenQuestionIds;\n"
        "                  setPracticeQuestions(mergeQuestionBanks(BASE_RAW_QUESTIONS, merged, latestHidden));\n"
        "                  return merged;\n"
        "                });\n"
        "              }\n"
        "              if (cloudData.currentIndex !== undefined && cloudData.currentIndex !== null) {",
        "hydrateAll custom bank merge",
    )
    html = replace_once(
        html,
        "}, [userAnswers, leitnerBoxes, flagged, gamification, practiceIndex, userCustomMnemonics, currentUser, syncKey]);",
        "}, [userAnswers, leitnerBoxes, flagged, gamification, practiceIndex, userCustomMnemonics, customQuestions, customChapters, hiddenQuestionIds, currentUser, syncKey]);",
        "autoSync custom bank deps",
    )
    html = replace_once(
        html,
        "        setUserCustomMnemonics([]);\n        setPreviewImage(null);",
        "        setUserCustomMnemonics([]);\n        setCustomQuestions([]);\n        setCustomChapters([]);\n        setHiddenQuestionIds([]);\n        setIsQBankOpen(false);\n        setPracticeQuestions([...BASE_RAW_QUESTIONS]);\n        setPreviewImage(null);",
        "resetAllStudentMemoryState custom bank",
    )

    # 13. Wire all App references of RAW_QUESTIONS & CHAPTER_META to allQuestions & allChapters
    # (Skip non-App definitions & static comments; target exact App occurrences cleanly)
    app_split_marker = "function App() {"
    head_part, app_part = html.split(app_split_marker, 1)
    # Replace whole-word RAW_QUESTIONS / CHAPTER_META inside App only (never touch BASE_RAW_QUESTIONS / BASE_CHAPTER_META)
    app_part = re.sub(r"\bRAW_QUESTIONS\b", "allQuestions", app_part)
    app_part = re.sub(r"\bCHAPTER_META\b", "allChapters", app_part)
    html = head_part + app_split_marker + app_part

    # 14. Add custom question/chapter CRUD handlers right before handleExportBackup
    qbank_handlers = """      // --- OPEN EXTENSIBILITY CRUD HANDLERS ("ĐƯỜNG MỞ") ---
      const syncPracticeViewWithBank = (nextQs, nextSelectedChap = selectedChapter) => {
        if (activePracticeFilter || activeLabFilter) return;
        setPracticeQuestions(nextSelectedChap === 'all' ? nextQs : nextQs.filter(q => q.chapter === nextSelectedChap));
      };

      const handleAddCustomChapter = ({ short, name, examQuota }) => {
        const maxId = allChapters.reduce((m, c) => Math.max(m, Number(c.id) || 0), 0);
        const created = { id: maxId + 1, short, name: name || short, examQuota: Number(examQuota) || 5, isCustom: true };
        const nextChs = [...customChapters, created];
        setCustomChapters(nextChs);
        try { localStorage.setItem(SK.customChapters, JSON.stringify(nextChs)); } catch (e) {}
        setShuffleToast(`✅ Đã tạo chương mới: ${created.short}!`);
        return created;
      };

      const handleAddCustomQuestion = (qDraft) => {
        const maxId = allQuestions.reduce((m, q) => Math.max(m, Number(q.id) || 0), 0);
        const saved = { ...qDraft, id: maxId + 1, isCustom: true };
        const nextCustom = [...customQuestions, saved];
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, nextCustom);
        setCustomQuestions(nextCustom);
        try { localStorage.setItem(SK.customQuestions, JSON.stringify(nextCustom)); } catch (e) {}
        syncPracticeViewWithBank(nextMerged);
        setShuffleToast(`➕ Đã thêm câu hỏi #${saved.id}!`);
        return saved;
      };

      const handleImportBankJson = (parsed) => {
        const incomingQs = Array.isArray(parsed) ? parsed : (Array.isArray(parsed?.questions) ? parsed.questions : []);
        const incomingChs = Array.isArray(parsed?.chapters) ? parsed.chapters : [];
        if (incomingQs.length === 0 && incomingChs.length === 0) {
          throw new Error('Không tìm thấy trường "questions" hoặc "chapters" hợp lệ.');
        }
        const baseChIds = new Set(BASE_CHAPTER_META.map(c => Number(c.id)));
        const nextCustomChs = [...customChapters];
        let addedChapters = 0;
        incomingChs.forEach(c => {
          const cid = Number(c?.id);
          if (!cid || baseChIds.has(cid)) return;
          if (!nextCustomChs.some(x => Number(x.id) === cid)) {
            nextCustomChs.push({ ...c, id: cid, short: c.short || c.name || `Chương ${cid}`, name: c.name || c.short || `Chương ${cid}`, examQuota: Number(c.examQuota) || 5, isCustom: true });
            addedChapters++;
          }
        });
        let nextId = Math.max(
          allQuestions.reduce((m, q) => Math.max(m, Number(q.id) || 0), 0),
          BASE_RAW_QUESTIONS.length
        ) + 1;
        const existingCustomMap = new Map(customQuestions.map(q => [Number(q.id), q]));
        let addedQuestions = 0;
        incomingQs.forEach(raw => {
          if (!raw || !raw.prompt) return;
          const qType = ['mcq', 'fill_blank', 'true_false_study', 'matching', 'ordering', 'study'].includes(raw.type) ? raw.type : 'mcq';
          let assignedId = Number(raw.id);
          const collidesBase = BASE_RAW_QUESTIONS.some(bq => Number(bq.id) === assignedId);
          if (!assignedId || collidesBase) {
            assignedId = nextId++;
          } else {
            nextId = Math.max(nextId, assignedId + 1);
          }
          const chId = Number(raw.chapter) || 1;
          const chName = raw.chapterName || nextCustomChs.find(c => Number(c.id) === chId)?.name || BASE_CHAPTER_META.find(c => c.id === chId)?.name || `Chương ${chId}`;
          existingCustomMap.set(assignedId, { ...raw, id: assignedId, type: qType, chapter: chId, chapterName: chName, isCustom: true });
          addedQuestions++;
        });
        const nextCustomQs = Array.from(existingCustomMap.values()).sort((a, b) => a.id - b.id);
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, nextCustomQs);
        setCustomChapters(nextCustomChs);
        setCustomQuestions(nextCustomQs);
        try { localStorage.setItem(SK.customChapters, JSON.stringify(nextCustomChs)); } catch (e) {}
        try { localStorage.setItem(SK.customQuestions, JSON.stringify(nextCustomQs)); } catch (e) {}
        syncPracticeViewWithBank(nextMerged);
        setShuffleToast(`📥 Đã nhập +${addedQuestions} câu hỏi, +${addedChapters} chương!`);
        return { addedQuestions, addedChapters };
      };

      const handleDeleteCustomQuestion = (qId) => {
        const nextCustom = customQuestions.filter(q => Number(q.id) !== Number(qId));
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, nextCustom, hiddenQuestionIds);
        setCustomQuestions(nextCustom);
        try { localStorage.setItem(SK.customQuestions, JSON.stringify(nextCustom)); } catch (e) {}
        syncPracticeViewWithBank(nextMerged);
        setShuffleToast(`🗑️ Đã xóa câu tự thêm #${qId}.`);
      };

      const handleDeleteOrHideQuestion = (q) => {
        if (!q) return;
        if (allQuestions.length <= 1) {
          setShuffleToast('⚠️ Cần giữ lại ít nhất 1 câu hỏi trong ngân hàng!');
          return;
        }
        const ok = window.confirm(
          q.isCustom
            ? `Bạn có chắc muốn xóa vĩnh viễn câu tự thêm #${q.id} khỏi danh sách ôn thi?`
            : `Bạn có chắc muốn xóa/ẩn câu #${q.id} khỏi danh sách ôn thi?\n(Bạn vẫn có thể khôi phục lại bất cứ lúc nào trong "+ Câu hỏi → Quản lý")`
        );
        if (!ok) return;
        SoundFX.tick();
        let nextCustom = customQuestions;
        let nextHidden = hiddenQuestionIds;
        if (q.isCustom) {
          nextCustom = customQuestions.filter(item => Number(item.id) !== Number(q.id));
          setCustomQuestions(nextCustom);
          try { localStorage.setItem(SK.customQuestions, JSON.stringify(nextCustom)); } catch (e) {}
        } else {
          nextHidden = Array.from(new Set([...hiddenQuestionIds, Number(q.id)])).sort((a, b) => a - b);
          setHiddenQuestionIds(nextHidden);
          try { localStorage.setItem(SK.hiddenQuestionIds, JSON.stringify(nextHidden)); } catch (e) {}
        }
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, nextCustom, nextHidden);
        const filteredCurrent = practiceQuestions.filter(item => Number(item.id) !== Number(q.id));
        if (filteredCurrent.length > 0) {
          setPracticeQuestions(filteredCurrent);
          setPracticeIndex(prev => Math.min(prev, filteredCurrent.length - 1));
        } else {
          setSelectedChapter('all');
          setActivePracticeFilter(null);
          setActiveLabFilter(null);
          setPracticeQuestions(nextMerged);
          setPracticeIndex(0);
        }
        setShuffleToast(`🗑️ Đã xóa câu #${q.id}${q.isCustom ? '' : ' (vào "+ Câu hỏi → Quản lý" để khôi phục nếu cần)'}`);
      };

      const handleRestoreHiddenQuestion = (qId) => {
        const nextHidden = hiddenQuestionIds.filter(id => Number(id) !== Number(qId));
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, customQuestions, nextHidden);
        setHiddenQuestionIds(nextHidden);
        try { localStorage.setItem(SK.hiddenQuestionIds, JSON.stringify(nextHidden)); } catch (e) {}
        syncPracticeViewWithBank(nextMerged);
        setShuffleToast(`↺ Đã khôi phục câu #${qId}!`);
      };

      const handleRestoreAllHiddenQuestions = () => {
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, customQuestions, []);
        setHiddenQuestionIds([]);
        try { localStorage.removeItem(SK.hiddenQuestionIds); } catch (e) {}
        syncPracticeViewWithBank(nextMerged);
        setShuffleToast('↺ Đã khôi phục toàn bộ câu hỏi gốc đã ẩn!');
      };

      const handleDeleteCustomChapter = (chapId) => {
        const hasQs = customQuestions.some(q => Number(q.chapter) === Number(chapId));
        if (hasQs && !window.confirm('Chương này đang có câu hỏi tự thêm. Xóa chương và các câu hỏi trong chương?')) return;
        const nextChs = customChapters.filter(c => Number(c.id) !== Number(chapId));
        const nextQs = customQuestions.filter(q => Number(q.chapter) !== Number(chapId));
        const nextMerged = mergeQuestionBanks(BASE_RAW_QUESTIONS, nextQs, hiddenQuestionIds);
        setCustomChapters(nextChs);
        setCustomQuestions(nextQs);
        try { localStorage.setItem(SK.customChapters, JSON.stringify(nextChs)); } catch (e) {}
        try { localStorage.setItem(SK.customQuestions, JSON.stringify(nextQs)); } catch (e) {}
        if (selectedChapter === Number(chapId)) setSelectedChapter('all');
        syncPracticeViewWithBank(nextMerged, selectedChapter === Number(chapId) ? 'all' : selectedChapter);
      };

      const handleClearCustomQuestions = () => {
        setCustomQuestions([]);
        setCustomChapters([]);
        try { localStorage.removeItem(SK.customQuestions); localStorage.removeItem(SK.customChapters); } catch (e) {}
        setSelectedChapter('all');
        setActivePracticeFilter(null);
        setActiveLabFilter(null);
        setPracticeQuestions(mergeQuestionBanks(BASE_RAW_QUESTIONS, [], hiddenQuestionIds));
        setPracticeIndex(0);
        setShuffleToast('↺ Đã xóa toàn bộ câu tự thêm, về ngân hàng gốc.');
      };

      const handleOpenQuestionById = (qId) => {
        setMode('practice');
        setSelectedChapter('all');
        setActivePracticeFilter(null);
        setActiveLabFilter(null);
        const list = mergeQuestionBanks(BASE_RAW_QUESTIONS, customQuestions, hiddenQuestionIds);
        setPracticeQuestions(list);
        const idx = list.findIndex(q => Number(q.id) === Number(qId));
        setPracticeIndex(idx !== -1 ? idx : 0);
      };

      const handleExportBackup = () => {"""
    html = replace_once(html, "      const handleExportBackup = () => {", qbank_handlers, "qbank CRUD handlers")

    # Backup metadata & import customQuestions/customChapters
    html = replace_once(
        html,
        "appName: 'EduQuiz Dược Lâm Sàng - BY KIETTRAN-D4A',",
        "appName: 'EduQuiz Thực Hành Pháp Chế Dược - BY KIETTRAN-D4A',",
        "Export backup appName",
    )
    html = replace_once(
        html,
        "          flagged,\n          userAnswers\n        }, null, 2));",
        "          flagged,\n          userAnswers,\n          customQuestions,\n          customChapters,\n          hiddenQuestionIds\n        }, null, 2));",
        "Export backup custom bank fields",
    )
    html = replace_once(
        html,
        "EduQuiz_DLS_Backup_${syncKey}_${dateStr}.json",
        "EduQuiz_THPCD_Backup_${syncKey}_${dateStr}.json",
        "Export backup filename",
    )
    html = replace_once(
        html,
        "            if (parsed.syncKey) {",
        "            if (Array.isArray(parsed.customChapters)) {\n"
        "              setCustomChapters(parsed.customChapters);\n"
        "              try { localStorage.setItem(SK.customChapters, JSON.stringify(parsed.customChapters)); } catch (e) {}\n"
        "            }\n"
        "            if (Array.isArray(parsed.hiddenQuestionIds)) {\n"
        "              const nextHidden = Array.from(new Set(parsed.hiddenQuestionIds.map(Number).filter(Boolean))).sort((a, b) => a - b);\n"
        "              setHiddenQuestionIds(nextHidden);\n"
        "              try { localStorage.setItem(SK.hiddenQuestionIds, JSON.stringify(nextHidden)); } catch (e) {}\n"
        "            }\n"
        "            if (Array.isArray(parsed.customQuestions)) {\n"
        "              setCustomQuestions(parsed.customQuestions);\n"
        "              try { localStorage.setItem(SK.customQuestions, JSON.stringify(parsed.customQuestions)); } catch (e) {}\n"
        "              const nextH = Array.isArray(parsed.hiddenQuestionIds) ? parsed.hiddenQuestionIds : hiddenQuestionIds;\n"
        "              setPracticeQuestions(mergeQuestionBanks(BASE_RAW_QUESTIONS, parsed.customQuestions, nextH));\n"
        "            }\n"
        "            if (parsed.syncKey) {",
        "Import backup custom bank restore",
    )

    # 15. Keyboard shortcut Q + Esc closes isQBankOpen
    html = replace_once(
        html,
        "            setIsHandbookOpen(false);\n            setIsMatrixOpen(false);",
        "            setIsHandbookOpen(false);\n            setIsQBankOpen(false);\n            setIsMatrixOpen(false);",
        "Esc closes isQBankOpen",
    )
    html = replace_once(
        html,
        "          if (e.key === 'h' || e.key === 'H') {\n"
        "            e.preventDefault();\n"
        "            setIsToolsMenuOpen(false);\n"
        "            setIsHandbookOpen(prev => !prev);\n"
        "            return;\n"
        "          }",
        "          if (e.key === 'h' || e.key === 'H') {\n"
        "            e.preventDefault();\n"
        "            setIsToolsMenuOpen(false);\n"
        "            setIsHandbookOpen(prev => !prev);\n"
        "            return;\n"
        "          }\n"
        "          if (e.key === 'q' || e.key === 'Q') {\n"
        "            e.preventDefault();\n"
        "            setIsToolsMenuOpen(false);\n"
        "            setIsQBankOpen(prev => !prev);\n"
        "            return;\n"
        "          }",
        "Hotkey Q",
    )
    html = replace_once(
        html,
        "if (isLabRefOpen || isHandbookOpen || isMatrixOpen || isTimerModalOpen || isTimeoutModalOpen || isProfileOpen || isSyncOpen || isExamConfirmOpen) {",
        "if (isLabRefOpen || isHandbookOpen || isQBankOpen || isMatrixOpen || isTimerModalOpen || isTimeoutModalOpen || isProfileOpen || isSyncOpen || isExamConfirmOpen) {",
        "Shortcut modal guard",
    )
    html = replace_once(
        html,
        "isLabRefOpen, isHandbookOpen, isMatrixOpen, isTimerModalOpen,",
        "isLabRefOpen, isHandbookOpen, isQBankOpen, isMatrixOpen, isTimerModalOpen,",
        "Shortcut effect deps",
    )

    # 16. matchedHandbookItems & handleFilterByLabGroup & fill_blank label/hint
    html = replace_once(
        html,
        """      const matchedHandbookItems = useMemo(() => {
        if (!currentQ) return [];
        const fullText = getQuestionSearchText(currentQ);
        return [...CLINICAL_HANDBOOK_ITEMS, ...userCustomMnemonics].filter(m =>
          Array.isArray(m.tags) && m.tags.some(tag => fullText.includes(tag.toLowerCase()))
        );
      }, [currentQ, userCustomMnemonics]);""",
        """      const matchedHandbookItems = useMemo(() => {
        if (!currentQ) return [];
        const fullText = getQuestionSearchText(currentQ);
        const chapterCat = 'ch' + currentQ.chapter;
        return [...HANDBOOK_ITEMS, ...userCustomMnemonics].filter(m =>
          m.chapterId === currentQ.chapter ||
          m.category === chapterCat ||
          (Array.isArray(m.tags) && m.tags.some(tag => fullText.includes(tag.toLowerCase())))
        ).sort((a, b) => {
          const aOwn = (a.chapterId === currentQ.chapter || a.category === chapterCat) ? 1 : 0;
          const bOwn = (b.chapterId === currentQ.chapter || b.category === chapterCat) ? 1 : 0;
          if (aOwn !== bOwn) return bOwn - aOwn;
          return (b.isCustom ? 1 : 0) - (a.isCustom ? 1 : 0);
        });
      }, [currentQ, userCustomMnemonics]);""",
        "matchedHandbookItems",
    )
    html = replace_once(
        html,
        """        } else if (activeLabFilter) {
          setPracticeQuestions(allQuestions.filter(q => activeLabFilter.keywords.some(kw => getQuestionSearchText(q).includes(kw))));""",
        """        } else if (activeLabFilter) {
          const kwMatched = allQuestions.filter(q => (activeLabFilter.keywords || []).some(kw => getQuestionSearchText(q).includes(kw)));
          setPracticeQuestions(kwMatched.length > 0 ? kwMatched : (activeLabFilter.chapterId ? allQuestions.filter(q => q.chapter === activeLabFilter.chapterId) : [...allQuestions]));""",
        "handleResetOrder activeLabFilter",
    )
    html = replace_once(
        html,
        """      const handleFilterByLabGroup = (group) => {
        const matched = allQuestions.filter(q => group.keywords.some(kw => getQuestionSearchText(q).includes(kw)));
        if (matched.length > 0) {
          setMode('practice');
          setSelectedChapter('all');
          setActivePracticeFilter(null);
          setActiveLabFilter(group);
          setPracticeQuestions(matched);
          setPracticeIndex(0);
          setIsLabRefOpen(false);
          setShuffleToast(`🧪 Đã lọc ${matched.length} câu hỏi nhóm ${group.badge}!`);
        }
      };""",
        """      const handleFilterByLabGroup = (group) => {
        const kwMatched = allQuestions.filter(q => (group.keywords || []).some(kw => getQuestionSearchText(q).includes(kw)));
        const matched = kwMatched.length > 0
          ? kwMatched
          : (group.chapterId ? allQuestions.filter(q => q.chapter === group.chapterId) : []);
        if (matched.length > 0) {
          setMode('practice');
          setSelectedChapter('all');
          setActivePracticeFilter(null);
          setActiveLabFilter(group);
          setPracticeQuestions(matched);
          setPracticeIndex(0);
          setIsLabRefOpen(false);
          setShuffleToast(`⚖️ Đã lọc ${matched.length} câu hỏi nhóm ${group.badge}!`);
        }
      };""",
        "handleFilterByLabGroup",
    )
    html = replace_once(
        html,
        """                          {currentQ.blanks.length > 1
                            ? <>Điền {currentQ.blanks.length} từ/cụm từ theo đúng thứ tự, ngăn cách bằng dấu <code className="px-1.5 py-0.5 bg-black/[0.06] dark:bg-white/[0.1] rounded text-[#007AFF] font-mono font-bold">/</code>:</>
                            : 'Nhập từ hoặc cụm từ còn thiếu vào ô bên dưới:'}""",
        """                          {currentQ.blanks.length > 1
                            ? <>Điền {currentQ.blanks.length} từ/cụm từ theo đúng thứ tự, ngăn cách bằng dấu <code className="px-1.5 py-0.5 bg-black/[0.06] dark:bg-white/[0.1] rounded text-[#007AFF] font-mono font-bold">;</code> (hoặc <code className="px-1 py-0.5 bg-black/[0.06] dark:bg-white/[0.1] rounded font-mono">/</code> nếu không chứa ngày):</>
                            : 'Nhập từ hoặc cụm từ còn thiếu vào ô bên dưới:'}""",
        "fill_blank separator instruction",
    )

    # 17. Dynamic exam quota labels & UI copy
    html = replace_once(
        html,
        "      const studentName = currentUser?.user_metadata?.full_name || currentUser?.email?.split('@')[0] || 'Sinh viên';",
        "      const examQuotaLabel = allChapters.map(c => c.examQuota).join('-');\n"
        "      const examTotalQuota = allChapters.reduce((acc, c) => acc + (c.examQuota || 0), 0);\n"
        "      const studentName = currentUser?.user_metadata?.full_name || currentUser?.email?.split('@')[0] || 'Sinh viên';",
        "examQuotaLabel constants",
    )
    html = replace_once(html, "                      Dược Lâm Sàng\n", "                      Thực Hành PCD\n", "Header H1")
    html = replace_once(html, 'title="Xem Hồ Sơ Dược Sĩ & Thành Tựu"', 'title="Xem Hồ Sơ Học Tập & Thành Tựu"', "Profile capsule title")
    html = replace_once(html, 'title="Công cụ Dược Lâm Sàng & Tiện ích • BY KIETTRAN-D4A"', 'title="Công cụ Thực Hành PCD & Tiện ích • BY KIETTRAN-D4A"', "Tools button title")
    html = replace_once(html, '<span className="hidden 2xl:inline">Lâm Sàng & Tiện Ích</span>', '<span className="hidden 2xl:inline">Pháp Chế & Tiện Ích</span>', "Tools button label")
    html = replace_once(
        html,
        "                    onOpenHandbook={() => { SoundFX.tick(); setIsToolsMenuOpen(false); setIsHandbookOpen(true); }}",
        "                    onOpenHandbook={() => { SoundFX.tick(); setIsToolsMenuOpen(false); setIsHandbookOpen(true); }}\n"
        "                    onOpenQBank={() => { SoundFX.tick(); setIsToolsMenuOpen(false); setIsQBankOpen(true); }}",
        "ToolsPopoverMenu onOpenQBank prop",
    )
    html = replace_once(html, "<span>🧪 {activeLabFilter.badge} ({practiceQuestions.length} câu)</span>", "<span>⚖️ {activeLabFilter.badge} ({practiceQuestions.length} câu)</span>", "Active filter badge")
    html = replace_once(html, "giúp ghi nhớ vững kiến thức Dược Lâm Sàng.", "giúp ghi nhớ vững kiến thức Thực Hành Pháp Chế Dược.", "Spaced intro")
    html = replace_once(html, "Chế Độ Thi Thử Dược Lâm Sàng", "Chế Độ Thi Thử Thực Hành Pháp Chế Dược", "Exam intro title")
    html = replace_once(
        html,
        "Mặc định <strong>60 phút – 50 câu hỏi</strong> trích ngẫu nhiên theo tỷ lệ 6 bài (6-6-12-12-8-6), hỗ trợ đầy đủ cả 6 dạng câu hỏi chuẩn PDF • <strong>BY KIETTRAN-D4A</strong>.",
        "Mặc định <strong>45 phút – {examTotalQuota} câu hỏi trọng tâm</strong> trích ngẫu nhiên theo tỷ lệ {allChapters.length} phần ({examQuotaLabel}), hỗ trợ đầy đủ cả 6 dạng câu hỏi tương tác • <strong>BY KIETTRAN-D4A</strong>.",
        "Exam intro subtitle",
    )
    html = replace_once(html, "🎯 Đề Chuẩn 50 Câu", "🎯 Đề Chuẩn {examTotalQuota} Câu", "Exam scope standard50 title")
    html = replace_once(
        html,
        "60 phút • Phân bổ tỷ lệ 6 bài (6-6-12-12-8-6)",
        "45 phút • Phân bổ {allChapters.length} phần ({examQuotaLabel})",
        "Exam scope standard50 desc",
    )
    html = replace_once(
        html,
        "examPool = shuffleArray(examPool);\n          durationMin = 60;",
        "examPool = shuffleArray(examPool);\n          durationMin = 45;",
        "Exam standard duration 45m",
    )
    html = replace_once(html, "Kết Quả Thi Thử Dược Lâm Sàng", "Kết Quả Thi Thử Thực Hành PCD", "Exam result title")
    html = replace_once(html, "btnText: 'Ôn 17 câu lưu ý đề gốc'", "btnText: 'Ôn các câu lưu ý gốc'", "Matrix review filter label")
    html = replace_once(html, "💊 Mở Sổ Tay Lâm Sàng (Phím H) →", "📜 Mở Sổ Tay Thực Hành PCD (Phím H) →", "Handbook banner CTA")
    html = replace_once(html, "🏆 Hồ Sơ Dược Sĩ & Thành Tựu", "🏆 Hồ Sơ Học Tập & Thành Tựu", "Profile modal title")
    html = replace_all_exact(html, "https://duoc-lam-sang.vercel.app", "https://thuc-hanh-pcd.vercel.app", 2, "Vercel fallback URL")
    html = replace_once(html, 'placeholder="VD: DLS-XXXXXX"', 'placeholder="VD: THPCD-XXXXXX"', "Sync key placeholder")
    html = replace_once(
        html,
        "Hệ thống ôn thi Dược Lâm Sàng • <span className=\"text-[#007AFF] font-bold\">BY KIETTRAN-D4A</span> • Ngân hàng {allQuestions.length} câu hỏi ({allChapters.length} bài chuẩn PDF)",
        "Hệ thống ôn thi Thực Hành Pháp Chế Dược • <span className=\"text-[#007AFF] font-bold\">BY KIETTRAN-D4A</span> • Ngân hàng {allQuestions.length} câu hỏi ({allChapters.length} mục • mốc ≤ 31/12/2025)",
        "Footer line 1",
    )
    html = replace_once(
        html,
        "<strong>W</strong> xét nghiệm & ClCR",
        "<strong>W</strong> tra cứu & dự trù",
        "Footer shortcut W",
    )
    html = replace_once(
        html,
        "<strong>H</strong> sổ tay |",
        "<strong>H</strong> sổ tay | <strong>Q</strong> + câu hỏi |",
        "Footer shortcut Q",
    )

    # Add "+ Câu hỏi" button at the end of the Chapter Bar
    html = replace_once(
        html,
        """                    <button
                      id="flag-toggle-btn\"""",
        """                    {mode === 'practice' && currentQ && (
                      <button
                        id="delete-question-btn"
                        type="button"
                        onClick={() => handleDeleteOrHideQuestion(currentQ)}
                        title="Xóa câu không cần thiết khỏi danh sách ôn thi (có thể khôi phục trong + Câu hỏi)"
                        className="flex items-center gap-1 px-2.5 sm:px-3 py-1 rounded-full text-xs font-semibold text-rose-600 dark:text-rose-400 bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/20 apple-press"
                      >
                        <span>🗑️</span>
                        <span>Xóa câu</span>
                      </button>
                    )}

                    <button
                      id="flag-toggle-btn\"""",
        "Card delete-question-btn",
    )

    # Add "+ Câu hỏi" button at the end of the Chapter Bar
    html = replace_once(
        html,
        """                    >
                      {c.short} ({c.count})
                    </button>
                  ))}
                </div>
              </div>
            )}""",
        """                    >
                      {c.short} ({c.count})
                    </button>
                  ))}
                  <button
                    id="open-qbank-manager-btn"
                    type="button"
                    onClick={() => { SoundFX.tick(); setIsQBankOpen(true); }}
                    title="Bổ sung câu hỏi mới, tạo chương mới, nhập/xuất JSON (Phím Q)"
                    className="px-3 py-1.5 rounded-full text-xs font-bold whitespace-nowrap transition-all apple-press bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30 flex items-center gap-1"
                  >
                    <span>+ Câu hỏi</span>
                    {customQuestions.length > 0 && (
                      <span className="px-1.5 py-0.2 rounded-full bg-emerald-600 text-white text-[10px] font-mono">
                        +{customQuestions.length}
                      </span>
                    )}
                  </button>
                </div>
              </div>
            )}""",
        "Chapter bar + Câu hỏi button",
    )

    # Update Matrix quick-jump to support arbitrary custom question IDs
    html = replace_once(
        html,
        """                          } else if (val >= 1 && val <= allQuestions.length) {
                            SoundFX.tick();
                            setActivePracticeFilter(null);
                            setActiveLabFilter(null);
                            setSelectedChapter('all');
                            setPracticeQuestions([...allQuestions]);
                            const idx = allQuestions.findIndex(item => item.id === val);
                            setPracticeIndex(idx !== -1 ? idx : 0);
                            setIsMatrixOpen(false);
                          }""",
        """                          } else if (allQuestions.some(item => item.id === val)) {
                            SoundFX.tick();
                            setActivePracticeFilter(null);
                            setActiveLabFilter(null);
                            setSelectedChapter('all');
                            setPracticeQuestions([...allQuestions]);
                            const idx = allQuestions.findIndex(item => item.id === val);
                            setPracticeIndex(idx !== -1 ? idx : 0);
                            setIsMatrixOpen(false);
                          }""",
        "Matrix quick-jump custom id",
    )

    # Modal usages
    html = replace_once(
        html,
        """          <LabReferenceModal
            isOpen={isLabRefOpen}
            onClose={() => setIsLabRefOpen(false)}
            onFilterQuestions={handleFilterByLabGroup}
            rawQuestions={allQuestions}
          />

          <ClinicalHandbookModal
            isOpen={isHandbookOpen}
            onClose={() => setIsHandbookOpen(false)}
            userMnemonics={userCustomMnemonics}
            onSaveCustom={(item) => {
              const updated = [item, ...userCustomMnemonics];
              setUserCustomMnemonics(updated);
              try { localStorage.setItem(SK.userMnemonics, JSON.stringify(updated)); } catch (e) {}
              setShuffleToast('✓ Đã lưu mẹo nhớ cá nhân!');
            }}
            onDeleteCustom={(id) => {
              if (!window.confirm('Xóa mẹo nhớ cá nhân này?')) return;
              const updated = userCustomMnemonics.filter(m => m.id !== id);
              setUserCustomMnemonics(updated);
              try { localStorage.setItem(SK.userMnemonics, JSON.stringify(updated)); } catch (e) {}
            }}
          />""",
        """          <LawReferenceModal
            isOpen={isLabRefOpen}
            onClose={() => setIsLabRefOpen(false)}
            onFilterQuestions={handleFilterByLabGroup}
            rawQuestions={allQuestions}
            chapters={allChapters}
          />

          <LawHandbookModal
            isOpen={isHandbookOpen}
            onClose={() => setIsHandbookOpen(false)}
            userMnemonics={userCustomMnemonics}
            chapters={allChapters}
            totalQuestionsCount={allQuestions.length}
            onSaveCustom={(item) => {
              const updated = [item, ...userCustomMnemonics];
              setUserCustomMnemonics(updated);
              try { localStorage.setItem(SK.userMnemonics, JSON.stringify(updated)); } catch (e) {}
              setShuffleToast('✓ Đã lưu mẹo nhớ cá nhân!');
            }}
            onDeleteCustom={(id) => {
              if (!window.confirm('Xóa mẹo nhớ cá nhân này?')) return;
              const updated = userCustomMnemonics.filter(m => m.id !== id);
              setUserCustomMnemonics(updated);
              try { localStorage.setItem(SK.userMnemonics, JSON.stringify(updated)); } catch (e) {}
            }}
          />

          <QuestionManagerModal
            isOpen={isQBankOpen}
            onClose={() => setIsQBankOpen(false)}
            allChapters={allChapters}
            allQuestions={allQuestions}
            customQuestions={customQuestions}
            customChapters={customChapters}
            hiddenQuestionIds={hiddenQuestionIds}
            onAddQuestion={handleAddCustomQuestion}
            onAddChapter={handleAddCustomChapter}
            onImportBank={handleImportBankJson}
            onDeleteCustomQuestion={handleDeleteCustomQuestion}
            onDeleteCustomChapter={handleDeleteCustomChapter}
            onClearCustomQuestions={handleClearCustomQuestions}
            onRestoreHiddenQuestion={handleRestoreHiddenQuestion}
            onRestoreAllHiddenQuestions={handleRestoreAllHiddenQuestions}
            onOpenQuestionById={handleOpenQuestionById}
          />""",
        "Modal component mounts",
    )

    # 18. Replace remaining stethoscope emojis with scale emoji
    html = html.replace("🩺", "⚖️")

    # 19. Responsive header breakpoints (guarantee 0px horizontal overflow at 649px split-screen & 820px iPad!)
    html = replace_once(
        html,
        """                    <span className="hidden sm:inline-flex px-1.5 py-0.5 text-[9px] xl:text-[10px] font-semibold tracking-wide rounded-full bg-blue-500/10 text-[#007AFF] dark:text-[#3898FF] border border-blue-500/20 whitespace-nowrap">
                      BY KIETTRAN-D4A
                    </span>""",
        """                    <span className="hidden md:inline-flex px-1.5 py-0.5 text-[9px] xl:text-[10px] font-semibold tracking-wide rounded-full bg-blue-500/10 text-[#007AFF] dark:text-[#3898FF] border border-blue-500/20 whitespace-nowrap">
                      BY KIETTRAN-D4A
                    </span>""",
        "Header inline badge breakpoint",
    )
    html = replace_once(
        html,
        """                  <span className="text-[8px] min-[360px]:text-[9px] font-semibold text-[#007AFF] dark:text-[#3898FF] block sm:hidden leading-none mt-0.5">
                    BY KIETTRAN-D4A
                  </span>""",
        """                  <span className="text-[8px] min-[360px]:text-[9px] font-semibold text-[#007AFF] dark:text-[#3898FF] block md:hidden leading-none mt-0.5">
                    BY KIETTRAN-D4A
                  </span>""",
        "Header stacked badge breakpoint",
    )
    html = replace_once(
        html,
        """              {/* Desktop Mode Switcher */}
              <div className="hidden sm:flex">
                {renderModeButtons(false)}
              </div>""",
        """              {/* Desktop Mode Switcher */}
              <div className="hidden xl:flex">
                {renderModeButtons(false)}
              </div>""",
        "Header mode switcher xl breakpoint",
    )
    html = replace_once(
        html,
        """            {/* Mobile Mode Segmented Bar */}
            <div className="sm:hidden flex items-center justify-center py-2 px-3 border-t border-black/[0.04] dark:border-white/[0.06] bg-black/[0.02] dark:bg-white/[0.02]">
              {renderModeButtons(true)}
            </div>""",
        """            {/* Mobile & Tablet Mode Segmented Bar */}
            <div className="xl:hidden flex items-center justify-center py-2 px-3 border-t border-black/[0.04] dark:border-white/[0.06] bg-black/[0.02] dark:bg-white/[0.02]">
              {renderModeButtons(true)}
            </div>""",
        "Header mobile/tablet mode bar xl breakpoint",
    )
    html = replace_once(
        html,
        """                  <span className="hidden sm:inline 2xl:hidden">
                    {syncStatus === 'syncing' ? 'Lưu...' : 'Sync'}
                  </span>""",
        """                  <span className="hidden md:inline 2xl:hidden">
                    {syncStatus === 'syncing' ? 'Lưu...' : 'Sync'}
                  </span>""",
        "Header Sync text md breakpoint",
    )
    html = replace_once(
        html,
        """                    <span className="hidden sm:inline 2xl:hidden">Tiện ích</span>""",
        """                    <span className="hidden md:inline 2xl:hidden">Tiện ích</span>""",
        "Header Tools text md breakpoint",
    )

    OUTPUT_PATH.write_text(html, encoding="utf-8")
    print(f"Built {OUTPUT_PATH} ({len(html):,} chars, {len(raw_questions)} base questions, {len(chapter_meta)} chapters).")


if __name__ == "__main__":
    main()
