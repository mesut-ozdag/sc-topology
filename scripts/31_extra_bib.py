"""Append hand-checked entries (no usable Crossref record) to references.bib."""
X=r'''
@inproceedings{honeybadger,
  author = {Torres, Christof Ferreira and Steichen, Mathis and State, Radu},
  title = {{The Art of The Scam: Demystifying Honeypots in Ethereum Smart Contracts}},
  booktitle = {28th USENIX Security Symposium (USENIX Security 19)},
  year = {2019},
  pages = {1591--1607}
}
@misc{huntsman,
  author = {Huntsman, Steve},
  title = {{Path homology as a stronger analogue of cyclomatic complexity}},
  year = {2020},
  howpublished = {arXiv:2003.00944},
  doi = {10.48550/arXiv.2003.00944}
}
@misc{greekthesis,
  author = {Panagiotopoulos, Panagiotis},
  title = {{Topological data analysis on program graphs for vulnerability detection in source code or smart contract}},
  year = {2026},
  howpublished = {Diploma thesis (in Greek), University of Patras, \url{https://hdl.handle.net/10889/32832}}
}
@misc{awsopen,
  author = {{Amazon Web Services}},
  title = {{AWS Public Blockchain Data}},
  howpublished = {Registry of Open Data on AWS, \url{https://registry.opendata.aws/aws-public-blockchain/}},
  year = {2026}
}
@misc{defihacklabs,
  author = {{SunWeb3Sec}},
  title = {{DeFiHackLabs: reproduce DeFi hacked incidents using Foundry}},
  howpublished = {GitHub repository, \url{https://github.com/SunWeb3Sec/DeFiHackLabs}},
  year = {2026}
}
@misc{swcreg,
  author = {{SmartContractSecurity}},
  title = {{SWC Registry: Smart Contract Weakness Classification and test cases}},
  howpublished = {GitHub repository, \url{https://github.com/SmartContractSecurity/SWC-registry}},
  year = {2024}
}
'''
b=open("manuscript/references_auto.bib").read()
import re
b=b.replace("booktitle = {Proceedings}","booktitle = {Proceedings of the IEEE International Conference on Data Mining (ICDM)}").replace("FRANKART","Frankart").replace("COUPLING TIME-AWARE MULTIPERSISTENCE KNOWLEDGE REPRESENTATION WITH SPATIO-SUPRA GRAPH CONVOLUTIONAL NETWORKS FOR TIME-SERIES FORECASTING","Coupling Time-Aware Multipersistence Knowledge Representation with Spatio-Supra Graph Convolutional Networks for Time-Series Forecasting")
for k,a in(("R0678","2211.01535"),("R0750","2305.06523")): b=re.sub(r"(\{"+k+r",(?:.|\n)*?howpublished = \{)arXiv\}",lambda m:m.group(1)+"arXiv:"+a+"}",b,count=1)
# Journal byline and issue, DOI 10.59256/ijire.20260704020.
b=b.replace("Chikkala, V V S R Harshadeep and V, Ramana Dr. K.", "Chikkala, V. V. S. R. Harshadeep and Ramana, K. V.")
b=b.replace("  pages = {180--192},\n  doi = {10.59256/ijire.20260704020}", "  volume = {7},\n  number = {4},\n  pages = {180--192},\n  doi = {10.59256/ijire.20260704020}") if "volume = {7},\n  number = {4},\n  pages = {180--192}" not in b else b
open("manuscript/references.bib","w").write(b.rstrip()+"\n"+X); print((b+X).count("\n@")+1)
