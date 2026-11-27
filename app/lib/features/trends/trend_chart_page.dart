import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/analysis/trend_stats.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/lottery_ball.dart';
import '../results/history_page.dart';
import '../rules/rules_page.dart';

class TrendChartPage extends StatefulWidget {
  const TrendChartPage({
    super.key,
    required this.draw,
    this.initialTool = '基本走势',
  });

  final LotteryDraw draw;
  final String initialTool;

  @override
  State<TrendChartPage> createState() => _TrendChartPageState();
}

class _TrendChartPageState extends State<TrendChartPage> {
  late String _tool;
  late Future<List<LotteryDraw>> _future;

  @override
  void initState() {
    super.initState();
    final tools = YiqicaiCatalog.trendTools(widget.draw.code);
    _tool = tools.contains(widget.initialTool) ? widget.initialTool : tools.first;
    _future = LotteryRepository.instance.historyForAsync(widget.draw.code, limit: 40);
  }

  @override
  Widget build(BuildContext context) {
    final title = YiqicaiCatalog.shortNames[widget.draw.code] ?? widget.draw.name;
    final tools = YiqicaiCatalog.trendTools(widget.draw.code);

    return Scaffold(
      appBar: AppBar(title: Text('$title$_tool')),
      body: Column(
        children: [
          SizedBox(
            height: 44.h,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              padding: EdgeInsets.symmetric(horizontal: 12.w, vertical: 8.h),
              itemCount: tools.length,
              separatorBuilder: (_, _) => SizedBox(width: 8.w),
              itemBuilder: (context, index) {
                final t = tools[index];
                final selected = t == _tool;
                return InkWell(
                  onTap: () {
                    if (t == '历史开奖' || t == '历史同期') {
                      Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => HistoryPage(draw: widget.draw)),
                      );
                      return;
                    }
                    if (t == '玩法规则') {
                      Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => const RulesPage()),
                      );
                      return;
                    }
                    setState(() => _tool = t);
                  },
                  borderRadius: BorderRadius.circular(14.r),
                  child: Container(
                    padding: EdgeInsets.symmetric(horizontal: 12.w, vertical: 6.h),
                    decoration: BoxDecoration(
                      color: selected ? AppColors.primary : AppColors.toolBg,
                      borderRadius: BorderRadius.circular(14.r),
                      border: Border.all(
                        color: selected ? AppColors.primary : const Color(0xFFFFD6D6),
                      ),
                    ),
                    child: Text(
                      t,
                      style: TextStyle(
                        fontSize: 12.sp,
                        color: selected ? Colors.white : AppColors.primary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
          Expanded(
            child: FutureBuilder<List<LotteryDraw>>(
              future: _future,
              builder: (context, snap) {
                if (snap.connectionState != ConnectionState.done) {
                  return const Center(
                    child: CircularProgressIndicator(color: AppColors.primary),
                  );
                }
                if (snap.hasError || (snap.data?.isEmpty ?? true)) {
                  return Center(
                    child: Text(
                      '暂无走势数据',
                      style: TextStyle(fontSize: 13.sp, color: AppColors.textMuted),
                    ),
                  );
                }
                final history = snap.data!;
                final stats = TrendStats.fromHistory(history, code: widget.draw.code);
                return _ToolBody(tool: _tool, stats: stats);
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _ToolBody extends StatelessWidget {
  const _ToolBody({
    required this.tool,
    required this.stats,
  });

  final String tool;
  final TrendStats stats;

  @override
  Widget build(BuildContext context) {
    if (tool.contains('冷热')) {
      return _HotColdView(stats: stats, pool: TrendStats.poolForTool(tool));
    }
    if (tool.contains('遗漏')) {
      return _OmissionView(stats: stats, pool: TrendStats.poolForTool(tool));
    }
    if (tool.contains('奇偶')) {
      return _RatioView(
        title: '奇偶分布（近${stats.oddEvenRecent.length}期）',
        rows: [
          for (var i = 0; i < stats.oddEvenRecent.length && i < 20; i++)
            (
              issue: stats.draws[i].issue,
              leftLabel: '奇${stats.oddEvenRecent[i].odd}',
              rightLabel: '偶${stats.oddEvenRecent[i].even}',
              left: stats.oddEvenRecent[i].odd,
              right: stats.oddEvenRecent[i].even,
            ),
        ],
      );
    }
    if (tool.contains('大小')) {
      return _RatioView(
        title: '大小分布（近${stats.bigSmallRecent.length}期）',
        rows: [
          for (var i = 0; i < stats.bigSmallRecent.length && i < 20; i++)
            (
              issue: stats.draws[i].issue,
              leftLabel: '大${stats.bigSmallRecent[i].big}',
              rightLabel: '小${stats.bigSmallRecent[i].small}',
              left: stats.bigSmallRecent[i].big,
              right: stats.bigSmallRecent[i].small,
            ),
        ],
      );
    }
    if (tool.contains('杀号') || tool.contains('定胆') || tool == '试机号') {
      return Center(
        child: Padding(
          padding: EdgeInsets.symmetric(horizontal: 32.w),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.construction_outlined, color: AppColors.primary, size: 36.sp),
              SizedBox(height: 12.h),
              Text(tool, style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.w700)),
              SizedBox(height: 8.h),
              Text(
                '策略类工具需专家/内容接口，当前为壳层',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 13.sp, color: AppColors.textSecondary),
              ),
            ],
          ),
        ),
      );
    }
    if (tool.contains('和值') || tool.contains('跨度') || tool.contains('定位') || tool.contains('012') || tool.contains('组选') || tool.contains('区段') || tool.contains('行列')) {
      return _SumSpanView(stats: stats, tool: tool);
    }
    return _BasicTrendView(
      stats: stats,
      pool: TrendStats.poolForTool(tool),
    );
  }
}

class _BasicTrendView extends StatelessWidget {
  const _BasicTrendView({required this.stats, required this.pool});

  final TrendStats stats;
  final TrendPool pool;

  @override
  Widget build(BuildContext context) {
    final rows = stats.draws.take(30).toList();
    return ListView(
      padding: EdgeInsets.fromLTRB(12.w, 4.h, 12.w, 24.h),
      children: [
        Text(
          '近${rows.length}期开奖 · 左右滑动查看号码',
          style: TextStyle(fontSize: 12.sp, color: AppColors.textMuted),
        ),
        SizedBox(height: 10.h),
        ...rows.map((d) {
          final nums = switch (pool) {
            TrendPool.red => d.numbers.where((n) => n.color == BallColor.red).toList(),
            TrendPool.blue => d.numbers.where((n) => n.color == BallColor.blue).toList(),
            TrendPool.all => d.numbers,
          };
          final show = nums.isEmpty ? d.numbers : nums;
          return Container(
            margin: EdgeInsets.only(bottom: 8.h),
            padding: EdgeInsets.fromLTRB(10.w, 10.h, 10.w, 10.h),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(10.r),
              border: Border.all(color: AppColors.border),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                SizedBox(
                  width: 72.w,
                  child: Text(
                    d.issue,
                    style: TextStyle(fontSize: 12.sp, fontWeight: FontWeight.w700),
                  ),
                ),
                Expanded(
                  child: LotteryBallRow(
                    numbers: show,
                    wrap: false,
                    ballSize: show.length > 10 ? 22.w : 26.w,
                    spacing: 4.w,
                  ),
                ),
              ],
            ),
          );
        }),
        SizedBox(height: 8.h),
        _MiniFreq(stats: stats.poolStats(pool == TrendPool.all ? TrendPool.red : pool)),
      ],
    );
  }
}

class _MiniFreq extends StatelessWidget {
  const _MiniFreq({required this.stats});

  final List<NumberStat> stats;

  @override
  Widget build(BuildContext context) {
    final sorted = [...stats]..sort((a, b) => b.hits.compareTo(a.hits));
    final top = sorted.take(8).toList();
    if (top.isEmpty) return const SizedBox.shrink();
    return Container(
      padding: EdgeInsets.all(12.w),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('出现次数 TOP', style: TextStyle(fontSize: 13.sp, fontWeight: FontWeight.w700)),
          SizedBox(height: 10.h),
          Wrap(
            spacing: 8.w,
            runSpacing: 8.h,
            children: [
              for (final s in top)
                Container(
                  padding: EdgeInsets.symmetric(horizontal: 8.w, vertical: 6.h),
                  decoration: BoxDecoration(
                    color: AppColors.primarySoft,
                    borderRadius: BorderRadius.circular(8.r),
                  ),
                  child: Text(
                    '${s.label} · ${s.hits}次',
                    style: TextStyle(fontSize: 11.sp, color: AppColors.primary, fontWeight: FontWeight.w600),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _HotColdView extends StatelessWidget {
  const _HotColdView({required this.stats, required this.pool});

  final TrendStats stats;
  final TrendPool pool;

  @override
  Widget build(BuildContext context) {
    final list = [...stats.poolStats(pool == TrendPool.all ? TrendPool.red : pool)]
      ..sort((a, b) => b.hits.compareTo(a.hits));
    final maxHits = list.isEmpty ? 1 : list.first.hits.clamp(1, 999);
    return ListView(
      padding: EdgeInsets.fromLTRB(12.w, 8.h, 12.w, 24.h),
      children: [
        Text(
          '冷热按近${stats.draws.length}期出现次数统计',
          style: TextStyle(fontSize: 12.sp, color: AppColors.textMuted),
        ),
        SizedBox(height: 10.h),
        for (final s in list.take(24))
          Padding(
            padding: EdgeInsets.only(bottom: 8.h),
            child: Row(
              children: [
                SizedBox(
                  width: 36.w,
                  child: Text(s.label, style: TextStyle(fontSize: 13.sp, fontWeight: FontWeight.w700)),
                ),
                Expanded(
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(4.r),
                    child: LinearProgressIndicator(
                      value: s.hits / maxHits,
                      minHeight: 10.h,
                      backgroundColor: const Color(0xFFF0F0F0),
                      color: s.hits >= maxHits * 0.6
                          ? AppColors.primary
                          : (s.hits == 0 ? AppColors.ballBlue : const Color(0xFFFF8A80)),
                    ),
                  ),
                ),
                SizedBox(width: 8.w),
                SizedBox(
                  width: 40.w,
                  child: Text(
                    '${s.hits}次',
                    textAlign: TextAlign.right,
                    style: TextStyle(fontSize: 11.sp, color: AppColors.textSecondary),
                  ),
                ),
              ],
            ),
          ),
      ],
    );
  }
}

class _OmissionView extends StatelessWidget {
  const _OmissionView({required this.stats, required this.pool});

  final TrendStats stats;
  final TrendPool pool;

  @override
  Widget build(BuildContext context) {
    final list = [...stats.poolStats(pool == TrendPool.all ? TrendPool.red : pool)]
      ..sort((a, b) => b.omission.compareTo(a.omission));
    return ListView.separated(
      padding: EdgeInsets.fromLTRB(12.w, 8.h, 12.w, 24.h),
      itemCount: list.length,
      separatorBuilder: (_, _) => SizedBox(height: 6.h),
      itemBuilder: (context, index) {
        final s = list[index];
        final hot = s.omission == 0;
        return Container(
          padding: EdgeInsets.symmetric(horizontal: 12.w, vertical: 10.h),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(10.r),
            border: Border.all(color: AppColors.border),
          ),
          child: Row(
            children: [
              Container(
                width: 34.w,
                height: 34.w,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: s.pool == BallColor.blue ? AppColors.ballBlue : AppColors.ballRed,
                ),
                child: Text(
                  s.label,
                  style: TextStyle(color: Colors.white, fontSize: 11.sp, fontWeight: FontWeight.w800),
                ),
              ),
              SizedBox(width: 12.w),
              Expanded(
                child: Text(
                  hot ? '本期开出' : '遗漏 ${s.omission} 期',
                  style: TextStyle(
                    fontSize: 13.sp,
                    fontWeight: FontWeight.w600,
                    color: hot ? AppColors.primary : AppColors.textPrimary,
                  ),
                ),
              ),
              Text(
                '出现 ${s.hits}',
                style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _RatioView extends StatelessWidget {
  const _RatioView({required this.title, required this.rows});

  final String title;
  final List<({String issue, String leftLabel, String rightLabel, int left, int right})> rows;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: EdgeInsets.fromLTRB(12.w, 8.h, 12.w, 24.h),
      children: [
        Text(title, style: TextStyle(fontSize: 12.sp, color: AppColors.textMuted)),
        SizedBox(height: 10.h),
        for (final r in rows)
          Container(
            margin: EdgeInsets.only(bottom: 8.h),
            padding: EdgeInsets.all(10.w),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(10.r),
              border: Border.all(color: AppColors.border),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(r.issue, style: TextStyle(fontSize: 12.sp, fontWeight: FontWeight.w700)),
                SizedBox(height: 8.h),
                Row(
                  children: [
                    Text(r.leftLabel, style: TextStyle(fontSize: 11.sp, color: AppColors.primary)),
                    SizedBox(width: 8.w),
                    Expanded(
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(4.r),
                        child: Row(
                          children: [
                            Expanded(
                              flex: r.left <= 0 && r.right <= 0 ? 1 : (r.left == 0 ? 1 : r.left),
                              child: Container(height: 8.h, color: AppColors.primary),
                            ),
                            Expanded(
                              flex: r.left <= 0 && r.right <= 0 ? 1 : (r.right == 0 ? 1 : r.right),
                              child: Container(height: 8.h, color: AppColors.ballBlue),
                            ),
                          ],
                        ),
                      ),
                    ),
                    SizedBox(width: 8.w),
                    Text(r.rightLabel, style: TextStyle(fontSize: 11.sp, color: AppColors.ballBlue)),
                  ],
                ),
              ],
            ),
          ),
      ],
    );
  }
}

class _SumSpanView extends StatelessWidget {
  const _SumSpanView({required this.stats, required this.tool});

  final TrendStats stats;
  final String tool;

  @override
  Widget build(BuildContext context) {
    final isSpan = tool.contains('跨度');
    return ListView.separated(
      padding: EdgeInsets.fromLTRB(12.w, 8.h, 12.w, 24.h),
      itemCount: stats.draws.length.clamp(0, 30),
      separatorBuilder: (_, _) => SizedBox(height: 8.h),
      itemBuilder: (context, index) {
        final d = stats.draws[index];
        final ints = [
          for (final n in d.numbers)
            if (n.color == BallColor.red || !d.numbers.any((x) => x.color == BallColor.blue))
              int.tryParse(n.value),
        ].whereType<int>().toList();
        final value = ints.isEmpty
            ? '-'
            : isSpan
                ? '${(ints.reduce((a, b) => a > b ? a : b) - ints.reduce((a, b) => a < b ? a : b))}'
                : '${ints.fold<int>(0, (a, b) => a + b)}';
        return Container(
          padding: EdgeInsets.symmetric(horizontal: 12.w, vertical: 12.h),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(10.r),
            border: Border.all(color: AppColors.border),
          ),
          child: Row(
            children: [
              Expanded(
                child: Text(d.issue, style: TextStyle(fontSize: 13.sp, fontWeight: FontWeight.w700)),
              ),
              Text(
                isSpan ? '跨度 $value' : '和值 $value',
                style: TextStyle(fontSize: 13.sp, color: AppColors.primary, fontWeight: FontWeight.w700),
              ),
            ],
          ),
        );
      },
    );
  }
}
