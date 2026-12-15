import java.io.File;
import java.util.*;
import org.jf.dexlib2.DexFileFactory;
import org.jf.dexlib2.Opcodes;
import org.jf.dexlib2.iface.ClassDef;
import org.jf.dexlib2.iface.reference.Reference;

// Check DEX member descriptors without loading or executing Android code.
public final class DexContract {
    private final Map<String, ClassDef> classes = new HashMap<>();
    private final Set<String> required = new TreeSet<>();
    private final Set<String> types = new TreeSet<>();

    private void load(String file, boolean app) throws Exception {
        var archive = DexFileFactory.loadDexContainer(new File(file), Opcodes.forApi(28));
        if (archive.getDexEntryNames().isEmpty()) throw new IllegalArgumentException(file);
        for (String name : archive.getDexEntryNames()) {
            var dex = archive.getEntry(name).getDexFile();
            for (var cl : dex.getClasses()) {
                if (classes.putIfAbsent(cl.getType(), cl) != null)
                    throw new IllegalArgumentException("duplicate " + cl.getType());
            }
            if (app) {
                for (var ref : dex.getTypeReferences()) {
                    String type = ref.getType().replaceFirst("^\\[+", "");
                    if (type.startsWith("L")) types.add(type);
                }
                for (var ref : dex.getMethodSection()) required.add(ref.toString());
                for (var ref : dex.getFieldSection()) required.add(ref.toString());
            }
        }
    }

    private boolean resolves(String owner, String signature, Set<String> seen) {
        if (!seen.add(owner)) return false;
        ClassDef cl = classes.get(owner);
        if (cl == null) return false;
        String full = owner + "->" + signature;
        Iterable<? extends Reference> members =
            signature.contains("(") ? cl.getMethods() : cl.getFields();
        for (var ref : members) if (full.equals(ref.toString())) return true;
        if (signature.startsWith("<")) return false;
        if (cl.getSuperclass() != null && resolves(cl.getSuperclass(), signature, seen)) return true;
        for (String iface : cl.getInterfaces())
            if (resolves(iface, signature, seen)) return true;
        return false;
    }

    public static void main(String[] args) throws Exception {
        DexContract audit = new DexContract();
        audit.load(args[0], true);
        int local = audit.classes.size();
        for (int i = 1; i < args.length; ++i) audit.load(args[i], false);
        Set<String> missing = new TreeSet<>(audit.types);
        missing.removeAll(audit.classes.keySet());
        for (String ref : audit.required) {
            String[] parts = ref.split("->", 2);
            if (!audit.resolves(parts[0], parts[1], new HashSet<>())) missing.add(ref);
        }
        System.out.printf("app_classes=%d types=%d members=%d unresolved=%d%n",
                          local, audit.types.size(), audit.required.size(), missing.size());
        for (String ref : missing) System.out.println(ref);
        if (!missing.isEmpty() || audit.required.isEmpty()) System.exit(1);
    }
}
