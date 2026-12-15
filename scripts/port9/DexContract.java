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
    private final Set<String> appTypes = new HashSet<>();
    private final Set<String> shadowed = new TreeSet<>();
    private final Set<String> duplicates = new TreeSet<>();
    private boolean parentFirst;

    private void load(String file, boolean app) throws Exception {
        var archive = DexFileFactory.loadDexContainer(new File(file), Opcodes.forApi(28));
        if (archive.getDexEntryNames().isEmpty()) throw new IllegalArgumentException(file);
        for (String name : archive.getDexEntryNames()) {
            var dex = archive.getEntry(name).getDexFile();
            for (var cl : dex.getClasses()) {
                String type = cl.getType();
                if (classes.putIfAbsent(type, cl) != null) {
                    if (app || !parentFirst)
                        throw new IllegalArgumentException("duplicate " + type);
                    if (!appTypes.contains(type) || !shadowed.add(type)) {
                        duplicates.add(type);
                        continue;
                    }
                    classes.put(type, cl);
                }
                if (app) appTypes.add(type);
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
        // Arrays inherit Object and expose a public clone intrinsic.
        if (owner.startsWith("[") && signature.equals("clone()Ljava/lang/Object;"))
            return classes.containsKey("Ljava/lang/Object;");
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
        audit.parentFirst = args[0].equals("--parent-first");
        int first = audit.parentFirst ? 1 : 0;
        audit.load(args[first], true);
        int local = audit.classes.size();
        for (int i = first + 1; i < args.length; ++i) audit.load(args[i], false);
        Set<String> seen = new HashSet<>();
        var queue = new ArrayDeque<>(audit.types);
        while (!queue.isEmpty()) {
            String name = queue.remove();
            if (!seen.add(name)) continue;
            if (audit.duplicates.contains(name))
                throw new IllegalArgumentException("ambiguous referenced class " + name);
            ClassDef cl = audit.classes.get(name);
            if (cl == null) continue;
            if (cl.getSuperclass() != null) queue.add(cl.getSuperclass());
            queue.addAll(cl.getInterfaces());
        }
        if (audit.parentFirst) System.out.println("shadowed=" + audit.shadowed.size());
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
