# Fixing Deviation：当前使用入口

**每日FD只用一个 primary；累计FD只保留三种。**

- [每日 primary：1,250天有效、剩1天缺失](DAILY_FD.md)。
- [三种累计指标](Cumulative%20FD%20Variants/README.md)：Net、Daily Absolute、Daily Absolute Intensity。
- [历史版本附录](appendix/README.md)：旧版本和原执行记录已归档。

Daily Absolute Intensity = Daily Absolute 累计FD / 区间预期定盘天数。零长度或累计值缺失时，平均值保持缺失。

构建入口：code/build_primary_fd.py；独立核对：code/verify_primary_fd.py；规格：docs/primary_fd_specification.md。已有回归没有重估，继续引用各自原来的归档输入。
