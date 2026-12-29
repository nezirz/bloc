"""Regenerate catalog.blood with Python 3 and the cloc 2.13 executable."""
import collections
import json
import pathlib
import subprocess
import sys
import tempfile

cloc = sys.argv[1]
with tempfile.TemporaryDirectory() as tmp:
    path = pathlib.Path(tmp) / "defs"
    subprocess.run([cloc, "--write-lang-def-incl-dup=" + str(path)], check=True)
    defs = {}
    for line in path.read_text().splitlines():
        if not line.startswith(" "):
            current = defs[line] = collections.defaultdict(list)
        else:
            key, _, value = line.strip().partition(" ")
            current[key].append(value)

# Resolve ambiguous extensions to a default. Content checks live in languages.blood.
defaults = dict(zip("al cj cl cls cs d f fnc for fs il inc inf jl jrxml m p P6 p6 PL pl pp pro rules sls ts ui v".split(),
    ["AL","Clojure","Lisp","Visual Basic","C#","D","Fortran 77","Oracle PL/SQL","Fortran 77","F#",".NET IL","PHP","Windows INF","Julia","Jasper Report XML/Template","MATLAB","Pascal","Raku","Raku","Perl","Perl","Pascal","IDL","udev rules","Scheme","TypeScript","XML (Qt/GTK)","Verilog-SystemVerilog"]))
for ext, lang in defaults.items():
    for name, d in defs.items():
        if ext in d["extension"]:
            d["extension"].remove(ext)
    if lang in defs:
        defs[lang]["extension"].append(ext)
defs["Brainfuck"] = dict(extension=["bf","b"], filter=[], filename=[], script_exe=[])
defs["Blood"] = dict(extension=["blood"], filter=["call_regexp_common C++"], filename=[], script_exe=[])
for name, ext in [("JSONC","jsonc"),("Ruby","gemspec"),("Ruby","rake"),("Python","pyw")]:
    if not any(ext in d["extension"] for d in defs.values()):
        defs.setdefault(name,collections.defaultdict(list))["extension"].append(ext)
        if name == "JSONC":
            defs[name]["filter"].append("call_regexp_common C++")

def markers(name, filters):
    f = "\n".join(filters)
    line = start = end = ""
    if "call_regexp_common C" in f:
        start, end = "/*", "*/"
    if "call_regexp_common C++" in f:
        line = "//"
    for token in ["//","--","#",";", "%",r"\%",r"\47","'","!",r"\!",r"\*","$$",r"\|","⍝",r"\+","REM","rem",r"\.","*"]:
        if r"remove_matches ^\s*" + token in filters or "remove_matches ^" + token in filters:
            line = "'" if token == r"\47" else token.lstrip("\\")
            break
    if "remove_html_comments" in f and not start:
        start, end = "<!--", "-->"
    for entry in filters:
        if entry.startswith("remove_between_general ") and len(entry.split()) == 3:
            _, start, end = entry.split()
    if "remove_nested_c_comments" in f:
        return "//","/*","*/"
    if "call_regexp_common C++" in f:
        line = "//"
        if name not in ("D","C3"):
            start,end = "/*","*/"
    if "remove_haskell_comments" in f:
        return "--","{-","-}"
    if "remove_f90_comments" in f or "remove_f77_comments" in f:
        return "!", "", ""
    if "docstring_to_C" in f and start == "/*" and name != "Pony":
        start = end = ""
    special = {
        "Velocity Template Language":("##","#**","*#"),
        "Smalltalk":("",'"','"'),"TLA+":("\\*","(*","*)"),"Forth":("\\","(",")"),
        "Clarity":(";;","",""),"WebAssembly":(";;","(;",";)"),"Gencat NLS":("$ ","",""),
        "Mako":("##","<%doc>","</%doc>"),"Hare":("//","",""),"Squirrel":("//","/*","*/"),
        "Imba":("# ","###","###"),"PO File":("#","",""),"Hoon":("::","",""),
        "Groovy":("//","/*","*/"),"Civet":("#","/*","*/"),"JCL":("//*","",""),
        "Focus":("-*","",""),"kvlang":("#","",""),"COBOL":("*","",""),
        "Slim":("/","",""),"Haml":("-#","<!--","-->"),"Luau":("--","--[[","]]"),
        "Windows Message File":(";","",""),"Raku":("#","=begin","=end"),
        "EJS":("","<%#","%>"),"Razor":("//","@*","*@"),"Smarty":("","{*","*}"),
        "CoCoA 5":("--","/*","*/"),"DIET":("//","",""),"Properties":("#","",""),
    }
    if name in special:
        return special[name]
    return {"Ruby":("#","=begin","=end"), "PowerShell":("#","<#","#>"),
            "Lem":("","(*","*)"),"OCaml":("","(*","*)"), "MATLAB":("%","%{","%}"), "Elixir":("#","",""),
            "Perl":("#","=pod","=cut"), "Lua":("--","--[[","]]"),
            "Julia":("#","#=","=#"),"CMake":("#","#[[","]]"),
            "CoffeeScript":("#","###","###"), "Assembly":("//","/*","*/"),
            "PHP":("//","/*","*/")}.get(name,(line,start,end))

rows = []
for name, data in sorted(defs.items()):
    row = [name, *markers(name, data["filter"])]
    flags = []
    f = "\n".join(data["filter"])
    if "call_regexp_common HTML" in f or "remove_html_comments" in f or name in ("EJS","Blade","Razor","Astro"):
        flags.append("html")
    if "docstring_to_C" in f or name in ("Elixir","Elixir Script","Groovy"):
        flags.append("doc")
    if "remove_nested_c_comments" in f or "remove_haskell_comments" in f:
        flags.append("nested")
    if r"remove_matches ^\s*#" in data["filter"]:
        flags.append("hash")
    row.extend(",".join(sorted(set(data[k]))) for k in ["extension","filename","script_exe"])
    row.append(",".join(flags))
    row.append(str(round(100*float(data.get("3rd_gen_scale",["1"])[0]))))
    assert all("\t" not in x for x in row)
    rows.append("\t".join(row))
literal = json.dumps("\n".join(rows), ensure_ascii=False).replace("$","$$")
pathlib.Path("catalog.blood").write_text(
    "// Generated by tools/catalog.py from cloc 2.13, Copyright 2006-2026 Al Danial.\n"
    "// SPDX-License-Identifier: GPL-2.0-or-later\nnamespace bloc\n\n"
    "fn catalog_data() -> str {\n    " + literal + "\n}\n")
