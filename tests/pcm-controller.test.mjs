import assert from "node:assert/strict";
import test from "node:test";

const controllerPath = new URL("../app/lib/pcm-controller.ts", import.meta.url);

function setup() {
  return import(`${controllerPath.href}?t=${Date.now()}-${Math.random()}`).then((mod) => {
    const secret = "test-only-secret";
    const controller = new mod.PcmControllerModel({
      controllerId: "PCM-OMEGA1A-EVT0",
      firmwareHash: "sha256:test-firmware",
      approvalSecret: secret,
    });
    const receipt = (action, bank, operationId) => mod.signApprovalReceipt({
      principal: "test-operator",
      operationId,
      action,
      bank,
      controllerId: controller.controllerId,
      firmwareHash: controller.firmwareHash,
    }, secret);
    return { mod, controller, receipt };
  });
}

test("SAFE mode exposes no PCM banks", async () => {
  const { controller, receipt } = await setup();
  assert.throws(
    () => controller.mapRegion("A", 0, 4096, receipt("map", "A", "safe-map")),
    /not available in SAFE/i,
  );
});

test("signed control receipt enables PERSISTENT bank A and journals the mapping", async () => {
  const { mod, controller, receipt } = await setup();
  controller.setMode(mod.PCM_MODES.PERSISTENT, receipt("set-mode", null, "mode-1"));
  const mapping = controller.mapRegion("A", 0x2000, 0x4000, receipt("map", "A", "map-1"));

  assert.equal(mapping.bank, "A");
  assert.equal(controller.mappings.length, 1);
  assert.equal(controller.journal.length, 2);
  assert.equal(controller.readRegister(mod.PCM_REGISTERS.JOURNAL_SEQ), 2);
});

test("PERSISTENT mode blocks experimental bank D", async () => {
  const { mod, controller, receipt } = await setup();
  controller.setMode(mod.PCM_MODES.PERSISTENT, receipt("set-mode", null, "mode-2"));
  assert.throws(
    () => controller.mapRegion("D", 0, 4096, receipt("map", "D", "map-d")),
    /bank D is not available/i,
  );
});

test("AI mode permits bank B while OMEGA mode permits bank D", async () => {
  const { mod, controller, receipt } = await setup();
  controller.setMode(mod.PCM_MODES.AI, receipt("set-mode", null, "mode-ai"));
  controller.mapRegion("B", 0, 8192, receipt("map", "B", "weights"));
  controller.setMode(mod.PCM_MODES.OMEGA, receipt("set-mode", null, "mode-omega"));
  controller.mapRegion("D", 0, 4096, receipt("map", "D", "experimental"));
  assert.deepEqual(controller.mappings.map((item) => item.bank), ["B", "D"]);
});

test("tampered approval receipt is rejected", async () => {
  const { controller, receipt } = await setup();
  const valid = receipt("set-mode", null, "mode-tamper");
  const tampered = { ...valid, principal: "other-principal" };
  assert.throws(() => controller.setMode("PERSISTENT", tampered), /invalid approval receipt signature/i);
});

test("snapshot restore preserves mode, mappings, telemetry, ECC, and journal", async () => {
  const { mod, controller, receipt } = await setup();
  controller.setMode(mod.PCM_MODES.AI, receipt("set-mode", null, "mode-restore"));
  controller.mapRegion("C", 0x1000, 0x2000, receipt("map", "C", "vectors"));
  controller.setTelemetry({ tempMilliC: 41_500, voltageMv: 950, currentMa: 810 });
  controller.injectError("correctable", receipt("inject-error", "C", "ecc-1"));

  const snapshot = controller.snapshot();
  const restored = new mod.PcmControllerModel({
    controllerId: controller.controllerId,
    firmwareHash: controller.firmwareHash,
    approvalSecret: "test-only-secret",
  });
  restored.restore(snapshot);

  assert.equal(restored.mode, mod.PCM_MODES.AI);
  assert.equal(restored.mappings[0].operationId, "vectors");
  assert.equal(restored.readRegister(mod.PCM_REGISTERS.TEMP_MILLIC), 41_500);
  assert.equal(restored.readRegister(mod.PCM_REGISTERS.ECC_CORRECTABLE), 1);
  assert.equal(restored.readRegister(mod.PCM_REGISTERS.JOURNAL_SEQ), 3);
});

test("restore rejects controller or firmware identity mismatch", async () => {
  const { mod, controller } = await setup();
  const snapshot = controller.snapshot();
  const wrong = new mod.PcmControllerModel({
    controllerId: "OTHER-CONTROLLER",
    firmwareHash: controller.firmwareHash,
    approvalSecret: "test-only-secret",
  });
  assert.throws(() => wrong.restore(snapshot), /controller identity mismatch/i);
});
