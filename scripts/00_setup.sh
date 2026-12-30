#!/usr/bin/env bash
# Downloads the public datasets and Solidity compilers from their official repositories.
set -e; mkdir -p datasets tools/solc
for r in smartbugs/smartbugs-curated DependableSystemsLab/SolidiFI-benchmark christoftorres/HoneyBadger SmartContractSecurity/SWC-registry blockchain-unica/ethereum-ponzi InPlusLab/DAppSCAN ZhangZhuoSJTU/Web3Bugs SunWeb3Sec/DeFiHackLabs smartbugs/smartbugs-wild; do
  [ -d "datasets/${r##*/}" ] || git clone -q --depth 1 "https://github.com/$r" "datasets/${r##*/}"; done
[ -d datasets/smartbugs-results ] || { git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/smartbugs/smartbugs-results datasets/smartbugs-results; (cd datasets/smartbugs-results && git checkout -q HEAD -- metadata README.md); }
for v in 0.4.{11..26} 0.5.{0..17} 0.6.12 0.7.6 0.8.19; do [ -f tools/solc/solc-$v ] || curl -sfL -o tools/solc/solc-$v https://github.com/ethereum/solidity/releases/download/v$v/solc-static-linux; done; chmod +x tools/solc/*
