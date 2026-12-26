# Benchmark data availability

The MIT license covers aioi's own software. For the numerical tables used in
the executable, see [third-party notices](../THIRD_PARTY_NOTICES) and the
[dependency record](../dependencies.lock.json). External datasets have their
own terms.

## What the archives contain

The eight validation archives with FASTA files originally held 799 alignment
files, counting repeat uses of the same family. The distributed copies retain
362 simulated alignments. The duplication trial, synteny anchor trial and
mixed synteny study each contribute 120. The five-hour terminal NNI study
contributes two. Their sequence contents are unchanged.

The five archives below omit the family input directories for 437 real-data
alignments. Their manifests identify the original inputs. The study reports
and scores refer to runs on those inputs. To repeat a run, obtain the
underlying data from the providers, reconstruct the selected families with
the linked scripts and check the input hashes against the original manifest.
Exact replay also needs the study-specific labels and control data.

| Study | Omitted alignments | Preparation |
| --- | ---: | --- |
| [Yeast duplication](yeast_duplication_20261111.md) | 46 | [Family selection](../benchmarks/yeast_duplication_20261111/prepare.py) |
| [Mixed synteny](locuskit_synteny_benchmark_20261112.md) | 46 | [Study runner](../benchmarks/locuskit_synteny_20261112/run.py) |
| [Yeast follow-up](locuskit_synteny_real_yeast_20261112.md) | 158 | [Follow-up selection](../benchmarks/locuskit_synteny_20261112/real_followup.py) |
| [Natural HGT pilot](natural_hgt_benchmark_20261111.md) | 53 | [Pilot preparation](../benchmarks/natural_hgt_20261111/prepare_pilot.py) |
| [Held-out controls](accuracy_sprint_20261112.md) | 134 | [Control selection](../benchmarks/natural_hgt_heldout_controls_20261112/prepare.py) |

### Yeast families

The yeast studies use [Yeast Gene Order Browser v7](http://ygob.ucd.ie/ygob/data/v7-Aug2012/)
pillars, proteins and ohnolog assignments together with independent flank
evidence. See [Byrne and Wolfe (2005)](https://genome.cshlp.org/content/15/10/1456).
Redistribution permission for the combined inputs could not be verified.
The two sets of 46 files cover the same 23 families under two masks.

### Plant families

The pilot uses grass alignments from [Raimondeau et al.](https://doi.org/10.1111/nph.19272)
on [Dryad](https://doi.org/10.5061/dryad.sbcc2fr9s) (CC0 1.0) and dodder
alignments from [Vogel et al.](https://doi.org/10.1038/s41467-018-04344-z)
on [OSF](https://osf.io/kqd9v/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
The analysis selects families, replaces identifying sequence headers and
uses additional references, labels and matched controls. The archive
licenses for the source alignments alone do not establish permission for
all these inputs. See the [source inventory and checks](natural_hgt_benchmark_20261111.md)
and [pilot provenance](validation/natural-hgt-20261111/pilot-input-provenance.json).

## Interpreting historical checksums

The study records preserve the checksums measured at the time of each run.
Private paths, machine names and connection details in scripts and logs have
been replaced with examples. Configure your own paths and hosts before running
the scripts. Checksums of a sanitized log, repacked archive or edited script
can differ from the recorded value. The table gives SHA-256 values for the
five archives with omitted inputs.

| Archive | Original | Distributed |
| --- | --- | --- |
| [locuskit-synteny-20261112](validation/locuskit-synteny-20261112/evidence.zip) | `fcf2a612ddfef996cc6ab1222423accf456254ae4412a30db6a252584005f9d0` | `8167707d9a2e6ef51318ddd41f54492cf3c0054ec1c602bfd3aa448418f3e1a0` |
| [locuskit-synteny-real-yeast-20261112](validation/locuskit-synteny-real-yeast-20261112/evidence.zip) | `3d84daafe8d9d361b151f6557b075f84cb5270cf79ab9899b54bf6613e11285b` | `66e5b3f93eda3999700f8a686863e257ea371b4e7e3e31c0cd84e76472070be0` |
| [natural-hgt-20261111](validation/natural-hgt-20261111/pilot-inputs.zip) | `cd94fb229d9d964fcfe941a31803b0e0c4f266cd061c44c355e6ae0bf38de64b` | `b9f61d77ba9f282028aa29301d2c309a9f926ec58c95c55f90210dd92df6f971` |
| [natural-hgt-heldout-controls-20261112](validation/natural-hgt-heldout-controls-20261112/inputs.zip) | `e571a1ddb1823ab7e57e3705684b0564f3fd5cd326faae3ec3e92926cf79042e` | `2fdb4e1a1ad9d2252008695ef5be8fd21b9a52c1a5749ce7e6a12130380c8547` |
| [yeast-duplication-20261111](validation/yeast-duplication-20261111/pilot-inputs.zip) | `1cd47daca7fbff07b2a62e71c6908c96bbba82ce67a5d760ed42897a93ac6605` | `42cb910fd6e979edffe525d1144d3e4a47b528bc9ad8c051bcc591c3b3817254` |
