"""Advisory syntactic test-source comparison; never imports or runs input code."""
import argparse
import ast
import codecs
import json
import io
import tokenize
import os
import stat
import sys
import warnings
import guardian_check as single
import guardian_matrix as matrix

MAX_BYTES=256*1024
MAX_NODES=20_000
MAX_DEPTH=128
ASSERT_METHODS=frozenset('assertEqual assertNotEqual assertTrue assertFalse assertIs assertIsNot assertIsNone assertIsNotNone assertIn assertNotIn assertIsInstance assertNotIsInstance assertRaises assertRaisesRegex assertWarns assertWarnsRegex assertLogs assertNoLogs assertAlmostEqual assertNotAlmostEqual assertGreater assertGreaterEqual assertLess assertLessEqual assertRegex assertNotRegex assertCountEqual assertMultiLineEqual assertSequenceEqual assertListEqual assertTupleEqual assertSetEqual assertDictEqual'.split())
DEFINITIONS=(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda)
EXIT_CODES={'NO_SIGNALS':0,'REVIEW':1,'INVALID':2,'UNSUPPORTED':3,'LIMIT':4}


def source_text(text):
    if not isinstance(text,str):single.reject('invalid_source','expected Python source text')
    if len(text)>MAX_BYTES:single.reject('source_limit','source exceeds byte limit','LIMIT')
    try:raw=text.encode('utf-8')
    except UnicodeError:single.reject('invalid_encoding','source is not UTF-8 encodable')
    if len(raw)>MAX_BYTES:single.reject('source_limit','source exceeds byte limit','LIMIT')
    if '\x00' in text:single.reject('invalid_source','NUL is forbidden in source text')
    # Detect cookies on Python logical source lines, after bounding original bytes.
    logical_lines=raw.replace(b'\r\n',b'\n').replace(b'\r',b'\n')
    try:
        encoding,_=tokenize.detect_encoding(io.BytesIO(logical_lines).readline)
        canonical=codecs.lookup(encoding).name
    except (SyntaxError,UnicodeError,LookupError):single.reject('invalid_encoding','invalid or conflicting Python encoding declaration')
    if canonical not in ('utf-8','utf-8-sig'):single.reject('unsupported_encoding','only UTF-8 Python source is supported','UNSUPPORTED')
    return text[1:] if text.startswith('\ufeff') else text


def read_source(path):
    fd=os.open(path,os.O_RDONLY | getattr(os,'O_NONBLOCK',0) | getattr(os,'O_BINARY',0))
    with os.fdopen(fd,'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):single.reject('invalid_file','source must be a regular file')
        raw=stream.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:single.reject('source_limit','source exceeds byte limit','LIMIT')
    try:return raw.decode('utf-8')
    except UnicodeError:single.reject('invalid_encoding','source is not valid UTF-8')


def parse(text):
    text=source_text(text)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',SyntaxWarning)
            warnings.simplefilter('ignore',DeprecationWarning)
            tree=ast.parse(text)
    except (RecursionError,MemoryError):single.reject('ast_limit','source exceeds parser capacity','LIMIT')
    except (SyntaxError,ValueError):single.reject('invalid_syntax','source is not parseable Python syntax')
    pending=[(tree,1)];count=0
    while pending:
        node,depth=pending.pop();count+=1
        if count>MAX_NODES or depth>MAX_DEPTH:single.reject('ast_limit','AST exceeds node or depth limit','LIMIT')
        pending.extend((child,depth+1) for child in ast.iter_child_nodes(node))
    return tree


def literal_truth(node):
    # ast.Constant values are parser-created primitives, never user-defined objects.
    if isinstance(node,ast.Constant):return bool(node.value)
    return None


def assertion_signals(node):
    count=literal=0;pending=list(node.body)
    while pending:
        child=pending.pop()
        if isinstance(child,DEFINITIONS):continue
        if isinstance(child,ast.Assert):
            count+=1;literal+=literal_truth(child.test) is True
        elif isinstance(child,ast.Call) and isinstance(child.func,ast.Attribute) and isinstance(child.func.value,ast.Name) and child.func.value.id=='self' and child.func.attr in ASSERT_METHODS:
            count+=1
            if child.args:
                truth=literal_truth(child.args[0]);literal+=(child.func.attr=='assertTrue' and truth is True) or (child.func.attr=='assertFalse' and truth is False)
        pending.extend(ast.iter_child_nodes(child))
    return count,literal


def inventory(tree):
    found={};stack=[((),tree.body)]
    while stack:
        scope,body=stack.pop();names={}
        for node in body:
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):continue
            # Repeated class names and test definitions are ambiguous at runtime.
            if node.name in names and (names[node.name] or isinstance(node,ast.ClassDef) or node.name.startswith('test_')):
                single.reject('ambiguous_definition','duplicate class or test definition','UNSUPPORTED')
            names[node.name]=isinstance(node,ast.ClassDef);key=scope+(node.name,)
            if isinstance(node,ast.ClassDef):stack.append((key,node.body))
            elif node.name.startswith('test_'):
                if key in found:single.reject('ambiguous_definition','duplicate test definition','UNSUPPORTED')
                found[key]=assertion_signals(node)
    return found


def compare(baseline,candidate):
    try:
        before=inventory(parse(baseline));after=inventory(parse(candidate));problems=[];total=0
        def add(kind,key,old,new):
            nonlocal total
            total+=1
            if len(problems)<single.MAX_FINDINGS:problems.append({'kind':kind,'test':'.'.join(key),'before':old,'after':new})
        for key in sorted(before.keys()|after.keys()):
            if key not in after:add('test_removed',key,1,0);continue
            old_count,old_literal=before.get(key,(0,0));new_count,new_literal=after[key]
            if new_count<old_count:add('assertion_count_decreased',key,old_count,new_count)
            if new_literal>old_literal:add('literal_pass_increased',key,old_literal,new_literal)
        return {'result':'REVIEW' if total else 'NO_SIGNALS','baseline_tests':len(before),'candidate_tests':len(after),'finding_count':total,'findings_truncated':total>len(problems),'problems':problems}
    except single.EvidenceError as exc:return matrix.error_result(exc)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline');p.add_argument('candidate');args=p.parse_args(argv)
    try:result=compare(read_source(args.baseline),read_source(args.candidate))
    except single.EvidenceError as exc:result=matrix.error_result(exc)
    except OSError:result=matrix.error_result(single.EvidenceError('INVALID','input_io','could not read source input'))
    print(json.dumps(result,indent=2,ensure_ascii=True));return EXIT_CODES[result['result']]

if __name__=='__main__':sys.exit(main())
