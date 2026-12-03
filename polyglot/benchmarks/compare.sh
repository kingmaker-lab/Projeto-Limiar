#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 2 ]]; then
    echo 'Uso: bash compare.sh baseline.json candidato.json' >&2
    exit 1
fi
jq -ne --slurpfile base "$1" --slurpfile next "$2" '
    $base[0] as $a | $next[0] as $b |
    def workloads: [.results[].workload] | sort;
    def environment: {platform,os,runtimes,flags};
    if $a.version != 1 or $b.version != 1 or
        ($a|environment) != ($b|environment) or ($a|workloads) != ($b|workloads)
    then error("benchmark environments or workloads differ")
    else
        [ $b.results[] as $row |
          $a.results[] | select(.workload == $row.workload) |
          {workload, seconds_before:.seconds, seconds_after:$row.seconds,
           rss_kib_before:.rss_kib, rss_kib_after:$row.rss_kib,
           review:($row.seconds > (.seconds * 1.25 + 0.05) or $row.rss_kib > (.rss_kib * 1.25 + 1024))}
        ]
    end
'
