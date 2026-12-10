import { createHmac, timingSafeEqual } from "node:crypto";

export const PCM_MODES = Object.freeze({
  SAFE: "SAFE",
  PERSISTENT: "PERSISTENT",
  AI: "AI",
  OMEGA: "OMEGA",
} as const);

export type PcmMode = (typeof PCM_MODES)[keyof typeof PCM_MODES];
export type PcmBank = "A" | "B" | "C" | "D";

export const PCM_BANKS = Object.freeze({
  A: { purpose: "system-state", base: 0x1000_0000, size: 0x1000_0000 },
  B: { purpose: "ai-weights", base: 0x2000_0000, size: 0x1000_0000 },
  C: { purpose: "vector-memory", base: 0x3000_0000, size: 0x1000_0000 },
  D: { purpose: "experimental-compute-memory", base: 0x4000_0000, size: 0x1000_0000 },
} as const);

export const PCM_REGISTERS = Object.freeze({
  CONTROL: 0x0000,
  STATUS: 0x0004,
  MODE: 0x0008,
  ERROR_INJECT: 0x0010,
  ECC_CORRECTABLE: 0x0014,
  ECC_UNCORRECTABLE: 0x0018,
  TEMP_MILLIC: 0x0020,
  VOLTAGE_MV: 0x0024,
  CURRENT_MA: 0x0028,
  JOURNAL_SEQ: 0x0030,
  MAILBOX_COMMAND: 0x0040,
  MAILBOX_STATUS: 0x0044,
} as const);

export interface ApprovalReceipt {
  principal: string;
  operationId: string;
  action: "map" | "unmap" | "set-mode" | "inject-error";
  bank: PcmBank | null;
  controllerId: string;
  firmwareHash: string;
  signature: string;
}

export interface Mapping {
  bank: PcmBank;
  offset: number;
  length: number;
  principal: string;
  operationId: string;
}

export interface JournalEntry {
  seq: number;
  action: ApprovalReceipt["action"];
  bank: PcmBank | null;
  offset: number | null;
  length: number | null;
  principal: string;
  operationId: string;
  committed: boolean;
}

export interface Telemetry {
  tempMilliC: number;
  voltageMv: number;
  currentMa: number;
}

export interface ControllerSnapshot {
  version: 1;
  controllerId: string;
  firmwareHash: string;
  mode: PcmMode;
  mappings: Mapping[];
  journal: JournalEntry[];
  telemetry: Telemetry;
  ecc: {
    correctable: number;
    uncorrectable: number;
  };
}

function canonicalReceiptPayload(receipt: Omit<ApprovalReceipt, "signature">): string {
  return JSON.stringify({
    principal: receipt.principal,
    operationId: receipt.operationId,
    action: receipt.action,
    bank: receipt.bank,
    controllerId: receipt.controllerId,
    firmwareHash: receipt.firmwareHash,
  });
}

export function signApprovalReceipt(
  receipt: Omit<ApprovalReceipt, "signature">,
  secret: string,
): ApprovalReceipt {
  if (!secret) throw new Error("approval secret is required");
  const signature = createHmac("sha256", secret)
    .update(canonicalReceiptPayload(receipt))
    .digest("hex");
  return { ...receipt, signature };
}

export class PcmControllerModel {
  readonly controllerId: string;
  readonly firmwareHash: string;
  #approvalSecret: string;
  #mode: PcmMode = PCM_MODES.SAFE;
  #mappings: Mapping[] = [];
  #journal: JournalEntry[] = [];
  #telemetry: Telemetry = { tempMilliC: 25_000, voltageMv: 1_000, currentMa: 0 };
  #ecc = { correctable: 0, uncorrectable: 0 };

  constructor(options: {
    controllerId: string;
    firmwareHash: string;
    approvalSecret: string;
  }) {
    if (!options.controllerId) throw new Error("controllerId is required");
    if (!options.firmwareHash) throw new Error("firmwareHash is required");
    if (!options.approvalSecret) throw new Error("approvalSecret is required");
    this.controllerId = options.controllerId;
    this.firmwareHash = options.firmwareHash;
    this.#approvalSecret = options.approvalSecret;
  }

  get mode(): PcmMode {
    return this.#mode;
  }

  get mappings(): readonly Mapping[] {
    return structuredClone(this.#mappings);
  }

  get journal(): readonly JournalEntry[] {
    return structuredClone(this.#journal);
  }

  readRegister(address: number): number {
    switch (address) {
      case PCM_REGISTERS.STATUS:
        return 1;
      case PCM_REGISTERS.MODE:
        return [PCM_MODES.SAFE, PCM_MODES.PERSISTENT, PCM_MODES.AI, PCM_MODES.OMEGA].indexOf(this.#mode);
      case PCM_REGISTERS.ECC_CORRECTABLE:
        return this.#ecc.correctable;
      case PCM_REGISTERS.ECC_UNCORRECTABLE:
        return this.#ecc.uncorrectable;
      case PCM_REGISTERS.TEMP_MILLIC:
        return this.#telemetry.tempMilliC;
      case PCM_REGISTERS.VOLTAGE_MV:
        return this.#telemetry.voltageMv;
      case PCM_REGISTERS.CURRENT_MA:
        return this.#telemetry.currentMa;
      case PCM_REGISTERS.JOURNAL_SEQ:
        return this.#journal.at(-1)?.seq ?? 0;
      default:
        throw new Error(`unsupported register 0x${address.toString(16)}`);
    }
  }

  setTelemetry(values: Partial<Telemetry>): void {
    this.#telemetry = { ...this.#telemetry, ...values };
  }

  setMode(mode: PcmMode, receipt: ApprovalReceipt): void {
    this.#authorize(receipt, "set-mode", null);
    if (!Object.values(PCM_MODES).includes(mode)) throw new Error("invalid PCM mode");
    this.#mode = mode;
    if (mode === PCM_MODES.SAFE) this.#mappings = [];
    this.#appendJournal(receipt, null, null);
  }

  mapRegion(
    bank: PcmBank,
    offset: number,
    length: number,
    receipt: ApprovalReceipt,
  ): Mapping {
    this.#authorize(receipt, "map", bank);
    this.#assertBankAllowed(bank);
    this.#assertRange(bank, offset, length);

    const mapping: Mapping = {
      bank,
      offset,
      length,
      principal: receipt.principal,
      operationId: receipt.operationId,
    };
    this.#mappings.push(mapping);
    this.#appendJournal(receipt, offset, length);
    return structuredClone(mapping);
  }

  unmapRegion(operationId: string, receipt: ApprovalReceipt): void {
    const mapping = this.#mappings.find((item) => item.operationId === operationId);
    if (!mapping) throw new Error("mapping not found");
    this.#authorize(receipt, "unmap", mapping.bank);
    this.#mappings = this.#mappings.filter((item) => item.operationId !== operationId);
    this.#appendJournal(receipt, mapping.offset, mapping.length);
  }

  injectError(kind: "correctable" | "uncorrectable", receipt: ApprovalReceipt): void {
    this.#authorize(receipt, "inject-error", receipt.bank);
    if (this.#mode === PCM_MODES.SAFE) throw new Error("error injection disabled in SAFE mode");
    this.#ecc[kind] += 1;
    this.#appendJournal(receipt, null, null);
  }

  snapshot(): ControllerSnapshot {
    return {
      version: 1,
      controllerId: this.controllerId,
      firmwareHash: this.firmwareHash,
      mode: this.#mode,
      mappings: structuredClone(this.#mappings),
      journal: structuredClone(this.#journal),
      telemetry: structuredClone(this.#telemetry),
      ecc: structuredClone(this.#ecc),
    };
  }

  restore(snapshot: ControllerSnapshot): void {
    if (snapshot.version !== 1) throw new Error("unsupported snapshot version");
    if (snapshot.controllerId !== this.controllerId) throw new Error("controller identity mismatch");
    if (snapshot.firmwareHash !== this.firmwareHash) throw new Error("firmware identity mismatch");
    this.#mode = snapshot.mode;
    this.#mappings = structuredClone(snapshot.mappings);
    this.#journal = structuredClone(snapshot.journal);
    this.#telemetry = structuredClone(snapshot.telemetry);
    this.#ecc = structuredClone(snapshot.ecc);
  }

  #appendJournal(receipt: ApprovalReceipt, offset: number | null, length: number | null): void {
    this.#journal.push({
      seq: (this.#journal.at(-1)?.seq ?? 0) + 1,
      action: receipt.action,
      bank: receipt.bank,
      offset,
      length,
      principal: receipt.principal,
      operationId: receipt.operationId,
      committed: true,
    });
  }

  #authorize(receipt: ApprovalReceipt, action: ApprovalReceipt["action"], bank: PcmBank | null): void {
    if (receipt.action !== action) throw new Error("receipt action mismatch");
    if (receipt.bank !== bank) throw new Error("receipt bank mismatch");
    if (receipt.controllerId !== this.controllerId) throw new Error("controller identity mismatch");
    if (receipt.firmwareHash !== this.firmwareHash) throw new Error("firmware identity mismatch");
    if (!receipt.principal || !receipt.operationId) throw new Error("receipt identity fields are required");

    const { signature, ...unsigned } = receipt;
    const expected = createHmac("sha256", this.#approvalSecret)
      .update(canonicalReceiptPayload(unsigned))
      .digest("hex");
    const providedBuffer = Buffer.from(signature, "hex");
    const expectedBuffer = Buffer.from(expected, "hex");
    if (
      providedBuffer.length !== expectedBuffer.length ||
      !timingSafeEqual(providedBuffer, expectedBuffer)
    ) {
      throw new Error("invalid approval receipt signature");
    }
  }

  #assertBankAllowed(bank: PcmBank): void {
    const allowed: Record<PcmMode, readonly PcmBank[]> = {
      SAFE: [],
      PERSISTENT: ["A", "C"],
      AI: ["A", "B", "C"],
      OMEGA: ["A", "B", "C", "D"],
    };
    if (!allowed[this.#mode].includes(bank)) {
      throw new Error(`bank ${bank} is not available in ${this.#mode} mode`);
    }
  }

  #assertRange(bank: PcmBank, offset: number, length: number): void {
    if (!Number.isSafeInteger(offset) || offset < 0) throw new Error("offset must be a non-negative integer");
    if (!Number.isSafeInteger(length) || length <= 0) throw new Error("length must be a positive integer");
    if (offset + length > PCM_BANKS[bank].size) throw new Error("mapping exceeds bank capacity");
  }
}
