import java.nio.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;
import org.jf.dexlib2.Opcodes;
import org.jf.dexlib2.dexbacked.DexBackedDexFile;
import org.jf.dexlib2.iface.instruction.ReferenceInstruction;

// Read-only DEX container views for the Samsung services and framework JARs.
public final class BatteryTrace extends DexBackedDexFile {
    private BatteryTrace(byte[] view) {
        super(Opcodes.forApi(28), view, 0, false);
    }

    static int validate(byte[] bytes, int offset) throws Exception {
        ByteBuffer b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
        String magic = new String(bytes, offset, 8, java.nio.charset.StandardCharsets.US_ASCII);
        boolean container = magic.equals("dex\n041\0");
        if (!container && !magic.equals("dex\n039\0")) throw new IllegalArgumentException("DEX version");
        int size = b.getInt(offset+32);
        int header = container ? 120 : 112;
        if (size < header || size > bytes.length-offset || b.getInt(offset+36) != header ||
            b.getInt(offset+40) != 0x12345678 ||
            (container ? (b.getInt(offset+112) != bytes.length || b.getInt(offset+116) != offset)
                       : (offset != 0 || size != bytes.length)))
            throw new IllegalArgumentException("DEX geometry");
        Adler32 sum = new Adler32();
        sum.update(bytes, offset+12, size-12);
        MessageDigest sha = MessageDigest.getInstance("SHA-1");
        sha.update(bytes, offset+32, size-32);
        if ((int)sum.getValue() != b.getInt(offset+8) ||
            !Arrays.equals(sha.digest(), Arrays.copyOfRange(bytes, offset+12, offset+32)))
            throw new IllegalArgumentException("DEX digest");
        return size;
    }

    static void scan(byte[] bytes, String entry) throws Exception {
        for (int offset=0; offset<bytes.length;) {
            int size = validate(bytes, offset);
            // 041 uses absolute offsets, including references to a shared string table.
            byte[] view = bytes.clone();
            if (offset != 0) System.arraycopy(bytes, offset, view, 0, 120);
            var dex = new BatteryTrace(view);
            for (var cl : dex.getClasses()) {
                String type = cl.getType();
                for (var method : cl.getMethods()) {
                    boolean counters = Boolean.getBoolean("batteryCounters");
                    if (counters || Boolean.getBoolean("batterySelector")) {
                        if (counters && !(type.equals("Landroid/os/Build$VERSION;") && method.getName().equals("<clinit>"))
                            && !type.startsWith("Lcom/android/server/battery/")
                            && !type.equals("Lcom/android/server/BatteryService;")) continue;
                        var body = method.getImplementation();
                        if (body == null) continue;
                        boolean found = false;
                        for (var op : body.getInstructions())
                            if (op instanceof ReferenceInstruction ref &&
                                ref.getReference().toString().endsWith("/sec_auth/qr_code")) found = true;
                        if (!found && !counters) continue;
                        System.out.println(method);
                        int pc = 0;
                        for (var op : body.getInstructions()) {
                            var line = new StringBuilder().append(pc).append(" ").append(op.getOpcode());
                            if (op instanceof org.jf.dexlib2.iface.instruction.OneRegisterInstruction reg)
                                line.append(" v").append(reg.getRegisterA());
                            if (counters && op instanceof org.jf.dexlib2.iface.instruction.FiveRegisterInstruction call) {
                                int[] registers = {call.getRegisterC(), call.getRegisterD(), call.getRegisterE(),
                                                   call.getRegisterF(), call.getRegisterG()};
                                for (int i = 0; i < call.getRegisterCount(); i++)
                                    line.append(" v").append(registers[i]);
                            }
                            if (counters && op instanceof org.jf.dexlib2.iface.instruction.TwoRegisterInstruction pair)
                                line.append(" v").append(pair.getRegisterB());
                            if (op instanceof org.jf.dexlib2.iface.instruction.NarrowLiteralInstruction val)
                                line.append(" literal=").append(val.getNarrowLiteral());
                            if (op instanceof ReferenceInstruction ref)
                                line.append(" ").append(ref.getReference());
                            if (op instanceof org.jf.dexlib2.iface.instruction.OffsetInstruction jump)
                                line.append(" target=").append(pc + jump.getCodeOffset());
                            System.out.println(line);
                            pc += op.getCodeUnits();
                        }
                        continue;
                    }
                    if (Boolean.getBoolean("wireless")) {
                        boolean reader = type.equals("Lcom/android/server/battery/BattUtils;")
                            && method.getName().equals("readNode");
                        if (!reader && !type.startsWith("Lcom/android/server/BatteryService")) continue;
                        var body = method.getImplementation();
                        if (body == null) continue;
                        int pc = 0;
                        var lines = new StringBuilder();
                        for (var insn : body.getInstructions()) {
                            if (reader && insn instanceof org.jf.dexlib2.iface.instruction.OneRegisterInstruction reg)
                                lines.append("v").append(reg.getRegisterA()).append(" ");
                            lines.append(pc).append(" ").append(insn.getOpcode());
                            if (insn instanceof ReferenceInstruction ref)
                                lines.append(" ").append(ref.getReference());
                            if (insn instanceof org.jf.dexlib2.iface.instruction.OffsetInstruction jump)
                                lines.append(" target=").append(pc + jump.getCodeOffset());
                            lines.append("\n");
                            pc += insn.getCodeUnits();
                        }
                        if (reader) for (var block : body.getTryBlocks())
                            for (var handler : block.getExceptionHandlers())
                                lines.append("catch ").append(block.getStartCodeAddress()).append("+")
                                    .append(block.getCodeUnitCount()).append(" ").append(handler.getExceptionType())
                                    .append(" at ").append(handler.getHandlerCodeAddress()).append("\n");
                        if (reader || lines.indexOf("wc_param_info") >= 0 || lines.indexOf("wc.param.offset") >= 0)
                            System.out.println(method + "\n" + lines);
                        continue;
                    }
                    if (Boolean.getBoolean("subBattery")) {
                        var code = method.getImplementation();
                        if (code != null) for (var insn : code.getInstructions()) {
                            if (insn instanceof ReferenceInstruction ref
                                && ref.getReference() instanceof org.jf.dexlib2.iface.reference.FieldReference field
                                && field.getDefiningClass().equals("Lcom/android/server/power/stats/BatteryStatsImpl;")
                                && (field.getName().equals("mSub_batt_temp") || field.getName().equals("mTempSubBattery")))
                                System.out.println(method.getDefiningClass()+"->"+method.getName()+" "
                                    +insn.getOpcode()+" "+field.getName()+":"+field.getType());
                        }
                        continue;
                    }
                    if (!(type.contains("BatteryStats") || type.contains("BatteryHistory"))) continue;
                    boolean worker = type.equals("Lcom/android/server/am/BatteryStatsService$$ExternalSyntheticLambda14;")
                        && method.getName().equals("run");
                    if (!method.getName().equals("setTemperatureNCurrent") && !worker) continue;
                    if (worker && !Boolean.getBoolean("dzk6")) continue;
                    System.out.println(entry+"+"+offset+" "+method);
                    var body = method.getImplementation();
                    if (body == null) continue;
                    for (var insn : body.getInstructions()) {
                        if (Boolean.getBoolean("dzk6") && type.equals("Lcom/android/server/am/BatteryStatsService;")
                            && insn instanceof org.jf.dexlib2.iface.instruction.TwoRegisterInstruction pair
                            && insn.getOpcode() == org.jf.dexlib2.Opcode.IPUT)
                            System.out.println("  CAPTURE_SLOT " + (pair.getRegisterA()-body.getRegisterCount()+7));
                        if (insn instanceof ReferenceInstruction ref)
                            System.out.println("  "+insn.getOpcode()+" "+ref.getReference());
                    }
                }
            }
            offset += size;
        }
    }

    public static void main(String[] args) throws Exception {
        for (String arg : args) try (var z = new ZipFile(arg)) {
            for (var e : Collections.list(z.entries())) {
                if (!e.getName().matches("classes[0-9]*\\.dex")) continue;
                if (e.getSize() <= 0 || e.getSize() > 128L<<20) throw new IllegalArgumentException("DEX size");
                try (var in = z.getInputStream(e)) {
                    scan(in.readAllBytes(), e.getName());
                }
            }
        }
    }
}
