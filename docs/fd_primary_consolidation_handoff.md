# 唯一 primary FD 与三种累计指标：2026-10-15

本次用户明确选定含28条残差填补、18天插值的1,250天日度版本为唯一primary，并要求归档其余每日与累计版本。

当前入口：preset/DAILY_FD.md（preset为 (preset)Cumulative Fixing Deviation between two adjustments）。每日文件：preset/output/daily_fd_primary.csv；登记：preset/config/daily_fd_version_selection.json。文件与此前插值短段填补版逐字节一致。

累计仅保留 Cumulative FD Variants/output/net/、daily_absolute/、daily_absolute_intensity/ 三个面板。平均日度仅对Daily Absolute生成，分母为interval_expected_days；零长度、累计缺失或区间不完整保持平均值缺失。具体数量和实际验证以模块output/results.json及independent_validation.json为准。

共享数值构造沿用原reset区间、最大horizon、完整性和打包revision定义；包含未调整记录。代码重构累计表，没有重新拟合每日FD，也没有重估已有Baseline、Two-Part或state图。

原六个目录树已移入preset/appendix/retired_versions/。appendix/relocation_registry.json保留原路径/hash与归档位置、修改前代码/配置/说明快照。原始输入未搬动、未改值；旧数值资产按内容校验并保留。现有分析原输入配置只改为对应的确切归档路径，不改系数或样本。FD20此前已用相同的1,250天数据，后续recipe改读统一registry；旧图仍是原执行结果。

当前命令：/usr/local/bin/python3.13 preset/code/build_primary_fd.py；随后运行preset/code/verify_primary_fd.py。全项目contract入口核对FE和新的primary合同；更早的全局清单不一致属于历史记录，不能通过改写冻结清单假装重现。当前目录清单由preset/code/update_preset_file_inventory.py单独维护。

此文件取代此前daily-primary选择、短段扩展和四种累计方案文档中的当前入口规则。旧文档的历史运行数字不改写。环境仍无完整依赖锁和根Git仓库；本次记录实际环境和源标识。

## 本次实际完成的核对

- 唯一每日primary与原选定1,250天插值版逐字节相同，28条短段填补和18天插值标签保留。
- 三个面板各314,633行；Net与Daily Absolute各238,869行可用，Daily Absolute Intensity为233,481行可用。这些不是回归样本量。
- 独立直接求和核对82,281个累计区间；预期天数、缺失、原点及信息日期一致。三个主变量与原同一插值构造逐项一致。
- 两项小样本测试实际通过；零长度、累计缺失和不完整区间不计算intensity。
- Baseline10组结果的只读独立核对通过；Two-Part六阶段的只读独立核对通过；FD20旧图的只读核对通过。未重估模型、未改变既有系数/样本/图。
- 整理前2,218份文件的原内容均可追溯；preset之外1,046份既有数值/样本/图片资产原位字节不变。

Baseline的旧清单把当前recipe配置与执行时配置混用；验证器现对recipe读取精确before-edit快照，数值输出仍直接校验。14份更早已存在的归档证据通过hash补充登记，没有重写旧执行记录。Finder的.DS_Store不作为研究资产校验。实际审计记录位于preset/appendix/consolidation_audit/。
