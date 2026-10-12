"""Benchmark-only API rename shim for frozen GPL MLMSC; never linked to aioi.
scikit-bio 0.7 removed TreeNode.deepcopy(); copy(deep=True) is its replacement.
No MLMSC scientific code is copied or changed.
"""
import runpy,sys
from pathlib import Path
from skbio import TreeNode
assert not hasattr(TreeNode,'deepcopy')
def deepcopy(self):return self.copy(deep=True)
TreeNode.deepcopy=deepcopy
# Confirm separate nodes and nested attributes, including subtree copies.
t=TreeNode.read(['(a:1,b:2)c;']);t.find('a').custom=[[1]];u=t.deepcopy();u.find('a').custom[0][0]=2
assert t.find('a').custom==[[1]] and u.find('a') is not t.find('a')
script=Path(sys.argv[1]).resolve();sys.argv=sys.argv[1:];sys.path.insert(0,str(script.parent))
runpy.run_path(str(script),run_name='__main__')
