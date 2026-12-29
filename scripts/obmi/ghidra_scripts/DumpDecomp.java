// Dump decompiled C for every function + function list.
//@category Export
import java.io.*;
import java.util.*;

import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;

public class DumpDecomp extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        String outPath = args.length > 0 ? args[0] : "decomp_all.c";
        File outFile = new File(outPath);
        PrintWriter pw = new PrintWriter(new OutputStreamWriter(new FileOutputStream(outFile), "UTF-8"));
        DecompInterface di = new DecompInterface();
        di.toggleCCode(true);
        di.toggleSyntaxTree(true);
        di.setSimplificationStyle("decompile");
        if (!di.openProgram(currentProgram)) {
            pw.println("// openProgram failed: " + di.getLastMessage());
            pw.close();
            return;
        }
        FunctionManager fm = currentProgram.getFunctionManager();
        List<Function> funcs = new ArrayList<>();
        FunctionIterator it = fm.getFunctions(true);
        while (it.hasNext()) funcs.add(it.next());
        pw.println("// functions: " + funcs.size());
        for (Function f : funcs) {
            if (monitor.isCancelled()) break;
            pw.println();
            pw.println("/* ================ FUNC " + f.getEntryPoint() + " " + f.getName()
                + " (body " + f.getBody().getMinAddress() + ".." + f.getBody().getMaxAddress() + ") ================ */");
            try {
                DecompileResults res = di.decompileFunction(f, 60, monitor);
                if (res != null && res.decompileCompleted()) {
                    pw.println(res.getDecompiledFunction().getC());
                } else {
                    pw.println("// DECOMPILE FAILED: " + (res == null ? "null" : res.getErrorMessage()));
                }
            } catch (Exception e) {
                pw.println("// EXCEPTION: " + e);
            }
        }
        pw.close();
        di.dispose();
        println("DumpDecomp wrote " + outFile.getAbsolutePath() + " funcs=" + funcs.size());
    }
}
