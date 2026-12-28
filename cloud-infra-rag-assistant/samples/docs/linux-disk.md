# Linux disk full runbook (sample)

Check usage with `df -h` and inodes with `df -i`. Find large directories with
`du -xh --max-depth=1 /var | sort -h`. Limit journal size with `journalctl --vacuum-size=500M`.
