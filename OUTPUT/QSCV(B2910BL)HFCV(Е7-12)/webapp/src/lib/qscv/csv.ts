/**
 * Журнал данных (методика §13) и обмен с qscv_final.py.
 *
 * Формат «methodology» — минимальный CSV методики, одна строка на апертуру:
 *   run,direction,step,v_before_V,v_after_V,a_s,b_s,i_avg_A,i_background_A,u_i_A,pre_settled,status
 *
 * Формат «qscv_final» — acquisition.csv офлайн-анализатора qscv_final.py:
 *   run,direction,step,v_before_V,v_after_V,a_s,b_s,i_A,u_i_A,leak_A,u_leak_ind_A,u_dt_s,pre_settled
 *
 * Формат «qscv_final_hf» — то же + колонки --derive-voltage (METHOD §11):
 *   …,vsource_before_V,vsource_after_V,ibias_before_A,ibias_after_A
 *   (v_before/v_after — реальные установившиеся напряжения DUT; реконструкция
 *   V_DUT = V_S − R·I_bias выполняется qscv_final.py из исходных колонок).
 *
 * HF-журнал «hf.csv» (METHOD §11) — одна строка на HF-измерение Е7-12:
 *   run,direction,step,start_s,end_s,plateau_start_s,plateau_end_s,frequency_Hz,g_S,b_S,vac_rms_V,vdc_V
 *
 * Отдельно сохраняются настройки (диапазоны, NPLC/aperture, таймеры, autozero/
 * фильтры, калибровка, температура, оснастка, подготовка) — метаданные JSON.
 */

import type { AcquisitionRow, JournalFormat, RunResult } from "./types";

/** Минимальная потеря точности: JS-строка числа — кратчайшая точная запись. */
function num(x: number): string {
  if (!isFinite(x)) return "";
  return String(x);
}

export const HEADER_METHODOLOGY =
  "run,direction,step,v_before_V,v_after_V,a_s,b_s,i_avg_A,i_background_A,u_i_A,pre_settled,status,is_guard";
export const HEADER_QSCV_FINAL =
  "run,direction,step,v_before_V,v_after_V,a_s,b_s,i_A,u_i_A,leak_A,u_leak_ind_A,u_dt_s,pre_settled,is_guard";
export const HEADER_QSCV_FINAL_HF =
  HEADER_QSCV_FINAL +
  ",vsource_before_V,vsource_after_V,ibias_before_A,ibias_after_A";
const HEADER_HF =
  "run,direction,step,start_s,end_s,plateau_start_s,plateau_end_s,frequency_Hz,g_S,b_S,vac_rms_V,vdc_V,is_guard";

function csvEscape(s: string): string {
  if (/[",\n;]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

export function journalCsv(run: RunResult, format: JournalFormat): string {
  const rows: string[] = [];
  rows.push(
    format === "methodology"
      ? HEADER_METHODOLOGY
      : format === "qscv_final_hf"
        ? HEADER_QSCV_FINAL_HF
        : HEADER_QSCV_FINAL,
  );
  for (const step of run.steps) {
    for (const ap of step.apertures) {
      if (format === "methodology") {
        const status = step.flags.length > 0 ? step.flags.join(";") : "OK";
        rows.push(
          [
            csvEscape(run.label),
            step.direction,
            step.step,
            num(step.vBefore_V),
            num(step.vAfter_V),
            num(ap.a_s),
            num(ap.b_s),
            num(ap.i_avg_A),
            num(ap.i_background_A),
            num(ap.u_i_A),
            step.preSettled ? "true" : "false",
            csvEscape(status),
            step.isGuard ? "true" : "false",
          ].join(","),
        );
      } else {
        const cells = [
          csvEscape(run.label),
          step.direction,
          step.step,
          num(step.vBefore_V),
          num(step.vAfter_V),
          num(ap.a_s),
          num(ap.b_s),
          num(ap.i_avg_A),
          num(ap.u_i_A),
          num(ap.i_background_A),
          num(0), // u_leak_ind_A — независимая неопределённость фона
          num(0), // u_dt_s — неопределённость границ окна
          step.preSettled ? "true" : "false",
          step.isGuard ? "true" : "false",
        ];
        if (format === "qscv_final_hf") {
          // --derive-voltage (METHOD §11): исходные данные концов шага
          cells.push(
            num(step.vSourceBefore_V ?? step.vBefore_V),
            num(step.vSourceAfter_V ?? step.vAfter_V),
            num(step.iBiasBefore_A ?? 0),
            num(step.iBiasAfter_A ?? 0),
          );
        }
        rows.push(cells.join(","));
      }
    }
  }
  return rows.join("\n") + "\n";
}

/**
 * HF-журнал (METHOD §11, hf.csv): одна строка на HF-измерение Е7-12.
 * Времена — на общей шкале шага (от начала перехода); границы плато —
 * фактические, не время приёма VISA. G/B — после штатных коррекций
 * в известной опорной плоскости; B > 0 для ёмкости (§9).
 */
export function hfCsv(run: RunResult): string {
  const rows: string[] = [HEADER_HF];
  for (const step of run.steps) {
    if (!step.hf) continue;
    for (const r of step.hf) {
      rows.push(
        [
          csvEscape(run.label),
          r.direction,
          r.step,
          num(r.start_s),
          num(r.end_s),
          num(r.plateauStart_s),
          num(r.plateauEnd_s),
          num(r.frequency_Hz),
          num(r.g_S),
          num(r.b_S),
          num(r.vacRms_V),
          num(r.vdc_V),
          step.isGuard ? "true" : "false",
        ].join(","),
      );
    }
  }
  return rows.join("\n") + "\n";
}

/** Совместные записи QS+HF (METHOD §9): связь по run/direction/step + диагностика. */
export function jointCsv(run: RunResult): string {
  const rows: string[] = [
    "run,direction,step,v_before_dut_V,v_after_dut_V,vdc_V,dc_diff_V,c_sec_F,u_c_F,c_p_hf_F,g_S,b_S,plateau_ok,pre_settled,is_guard,leak_A,det_t_stat,det_tripped,flags",
  ];
  for (const step of run.steps) {
    if (!step.hf || step.hf.length === 0) continue;
    let cMean = 0;
    let gMean = 0;
    for (const r of step.hf) {
      cMean += r.cP_F;
      gMean += r.g_S;
    }
    cMean /= step.hf.length;
    gMean /= step.hf.length;
    const allInside = step.hf.every((r) => r.insidePlateau);
    rows.push(
      [
        csvEscape(run.label),
        step.direction,
        step.step,
        num(step.vBefore_V),
        num(step.vAfter_V),
        num(step.hf[0].vdc_V),
        num(step.hf[0].vdcDiff_V),
        num(step.cSec_F),
        num(step.uC_F),
        num(cMean),
        num(gMean),
        num(step.hf[0].b_S),
        allInside ? "true" : "false",
        step.preSettled ? "true" : "false",
        step.isGuard ? "true" : "false",
        step.protection ? num(step.protection.iLeak_A) : "",
        step.protection && step.protection.tStat !== null ? num(step.protection.tStat) : "",
        step.protection && step.protection.tripped ? "true" : "false",
        csvEscape(step.flags.join(";") || "OK"),
      ].join(","),
    );
  }
  return rows.join("\n") + "\n";
}

/** Метаданные прогона (§13: «отдельно сохранить настройки»). */
export function journalMetadata(run: RunResult): string {
  return JSON.stringify(
    {
      run: {
        id: run.id,
        label: run.label,
        direction: run.direction,
        cycle: run.cycle,
        protocol: run.protocol,
        createdAt: run.createdAt,
        stopped: run.stopped,
        stopReason: run.stopReason,
        rampInfo: run.rampInfo,
        protection: run.protection
          ? {
              enabled: run.protection.enabled,
              triggered: run.protection.triggered,
              triggerStep: run.protection.triggerStep,
              triggerV_V: run.protection.triggerV_V,
              damaged: run.protection.damaged,
              damagedStep: run.protection.damagedStep,
            }
          : undefined,
        reversal: run.reversal,
      },
      config: run.config, // диапазоны, NPLC/aperture, таймеры, autozero/фильтры, подготовка, допуски
      dut: run.dut,
      timing: run.timing, // фактические границы окон (§6)
      energy: {
        wPortTotal_J: run.wPortTotal_J,
        dUTotal_J: run.dUTotal_J,
        dissipatedTotal_J: run.dissipatedTotal_J,
        loopArea_J: run.loopArea_J,
      },
      note: "Журнал: одна строка на апертуру (методика §13). Настройки сохранены отдельно. В отчёте разделить непосредственно измеренное, рассчитанное из данных и восстановленное по модели.",
    },
    null,
    2,
  );
}

const QSCV_REQUIRED = [
  "run",
  "direction",
  "step",
  "v_before_V",
  "v_after_V",
  "a_s",
  "b_s",
  "i_A",
  "u_i_A",
  "leak_A",
  "u_leak_ind_A",
  "u_dt_s",
  "pre_settled",
];

function splitCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"') {
        if (line[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        cur += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

/**
 * Разбор acquisition.csv (формат qscv_final.py). Ошибки собираются в errors,
 * исключения не выбрасываются (устойчивость API).
 */
export function parseAcquisitionCsv(text: string): { rows: AcquisitionRow[]; errors: string[] } {
  const rows: AcquisitionRow[] = [];
  const errors: string[] = [];
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length === 0) {
    return { rows, errors: ["Пустой CSV"] };
  }
  const header = splitCsvLine(lines[0]).map((h) => h.trim());
  const missing = QSCV_REQUIRED.filter((c) => !header.includes(c));
  if (missing.length > 0) {
    return { rows, errors: [`Отсутствуют обязательные столбцы: ${missing.join(", ")}`] };
  }
  const idx: Record<string, number> = {};
  header.forEach((h, i) => {
    idx[h] = i;
  });
  for (let li = 1; li < lines.length; li++) {
    const cells = splitCsvLine(lines[li]);
    const lineNo = li + 1;
    const getNum = (col: string): number => {
      const v = Number(cells[idx[col]]);
      if (!isFinite(v)) {
        errors.push(`Строка ${lineNo}: нечисловое значение «${col}» = «${cells[idx[col]]}»`);
        return NaN;
      }
      return v;
    };
    const preRaw = (cells[idx["pre_settled"]] ?? "").trim().toLowerCase();
    const row: AcquisitionRow = {
      run: (cells[idx["run"]] ?? "").trim(),
      direction: (cells[idx["direction"]] ?? "").trim(),
      step: getNum("step"),
      v_before_V: getNum("v_before_V"),
      v_after_V: getNum("v_after_V"),
      a_s: getNum("a_s"),
      b_s: getNum("b_s"),
      i_A: getNum("i_A"),
      u_i_A: getNum("u_i_A"),
      leak_A: getNum("leak_A"),
      u_leak_ind_A: getNum("u_leak_ind_A"),
      u_dt_s: getNum("u_dt_s"),
      pre_settled: preRaw === "true" || preRaw === "1",
    };
    if (errors.some((e) => e.startsWith(`Строка ${lineNo}:`))) continue;
    if (!row.run || !row.direction) {
      errors.push(`Строка ${lineNo}: пустые run/direction`);
      continue;
    }
    rows.push(row);
  }
  if (rows.length === 0 && errors.length === 0) {
    errors.push("Нет строк данных");
  }
  return { rows, errors };
}
