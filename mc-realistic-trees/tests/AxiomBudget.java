/*
 * Offline integration check for trusted, locally generated TXT only.
 * Use the unmodified 6.2.1 / MC 1.21.11 jar and Commons Lang 3 on the
 * classpath. No Minecraft classes, world or editor are initialized.
 */
import com.moulberry.axiom.mask.LuaJavaLoader;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.apache.bcel.classfile.*;
import org.luaj.vm2.*;
import org.luaj.vm2.compiler.LuaC;
import org.luaj.vm2.lib.*;
import org.luaj.vm2.lib.jse.*;
import org.luaj.vm2.luajc.JavaGen;

public class AxiomBudget {
    static final int CODE_LIMIT=8192, POOL_LIMIT=2048, UTF_LIMIT=4096, CLASS_LIMIT=3;
    int maxCode, maxPool, maxUtf, classes;
    final List<String> names=new ArrayList<>();
    void measure(JavaGen code) throws IOException {
        names.add(code.classname);
        var parsed=new ClassParser(new ByteArrayInputStream(code.bytecode),code.classname).parse();
        int largest=0;
        for(var method:parsed.getMethods()) {
            var body=method.getCode();
            if(body!=null) largest=Math.max(largest,body.getCode().length);
        }
        if(classes==0) System.out.print(" main="+largest);
        maxCode=Math.max(maxCode,largest);
        classes++;
        var pool=parsed.getConstantPool();
        maxPool=Math.max(maxPool,pool.getLength());
        for(var entry:pool.getConstantPool()) {
            if(entry instanceof ConstantUtf8 value) {
                // JVM class files carry modified UTF-8, with a two-byte length.
                var buffer=new ByteArrayOutputStream();
                new DataOutputStream(buffer).writeUTF(value.getBytes());
                maxUtf=Math.max(maxUtf,buffer.size()-2);
            }
        }
        if(code.inners!=null) for(var inner:code.inners) measure(inner);
    }

    // Numeric mock block IDs, preserving every property for ordered comparison.
    final Map<String,Integer> ids=new HashMap<>();
    final List<String> states=new ArrayList<>();
    LuaValue id(String s) {
        if(!ids.containsKey(s)) {ids.put(s,states.size()); states.add(s);}
        return LuaValue.valueOf(ids.get(s));
    }
    final Set<String> placed=new HashSet<>();
    Globals mocks(boolean trace) {
        Globals g=new Globals();
        g.load(new JseBaseLib());
        g.load(new Bit32Lib());
        g.load(new TableLib());
        g.load(new JseStringLib());
        g.load(new JseMathLib());
        g.set("x",1347);g.set("y",80);g.set("z",-672);
        final LuaValue air=id("minecraft:air");
        g.set("blocks",new LuaTable(){
            public LuaValue get(LuaValue key){return id("minecraft:"+key.checkjstring());}
        });
        g.set("withBlockProperty",new TwoArgFunction(){
            public LuaValue call(LuaValue b,LuaValue prop){
                String s=states.get(b.checkint());
                String sep=s.endsWith("]")?",":"[";
                return id((sep.equals(",")?s.substring(0,s.length()-1):s)+sep+prop.checkjstring()+"]");
            }
        });
        g.set("getBlock",new ThreeArgFunction(){
            public LuaValue call(LuaValue x,LuaValue y,LuaValue z){return air;}
        });
        g.set("setBlock",new VarArgFunction(){
            public Varargs invoke(Varargs args) {
                String key=(args.checkint(1)-1347)+","+(args.checkint(2)-81)+","+(args.checkint(3)+672);
                if(!placed.add(key)) throw new AssertionError("duplicate "+key);
                if(trace) System.out.println(key+" "+states.get(args.checkint(4)));
                return LuaValue.NIL;
            }
        });
        return g;
    }
    void run(Path path,boolean trace) throws Exception {
        String source=Files.readString(path).replace("$once$","-- $once$")
                .replaceAll("\\$boolean\\([^,]+,(true|false)\\)\\$","$1");
        var proto=LuaC.instance.compile(new ByteArrayInputStream(source.getBytes(StandardCharsets.UTF_8)),"script");
        var code=new JavaGen(proto,"com.moulberry.axiom.dynamic.LuaScript1234567890123456789","script.lua",false);
        System.out.print("MEASURE "+path.getParent().getFileName());
        measure(code);
        System.out.printf(" maxCode=%d maxPool=%d maxUtf=%d classes=%d%n",maxCode,maxPool,maxUtf,classes);
        if(maxCode>CODE_LIMIT || maxPool>POOL_LIMIT || maxUtf>UTF_LIMIT || classes>CLASS_LIMIT)
            throw new IllegalStateException("compiler budget exceeded before loading");
        var loader=new LuaJavaLoader(AxiomBudget.class.getClassLoader());
        var fn=loader.load(code,mocks(trace));
        for(String name:names)loader.loadClass(name);
        fn.call();
        System.out.println("LOADED writes="+placed.size());
    }
    public static void main(String[] args) throws Exception {
        boolean trace=args.length>0 && args[0].equals("--trace");
        if(args.length<=(trace?1:0))throw new IllegalArgumentException("pass [--trace] file_Axiom.txt ...");
        for(int i=trace?1:0;i<args.length;i++)new AxiomBudget().run(Path.of(args[i]).toAbsolutePath(),trace);
    }
}
