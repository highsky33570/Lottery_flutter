import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../widgets/lottery_ball.dart';
import '../../widgets/lottery_sub_bar.dart';
import '../../widgets/next_draw_countdown.dart';
import '../../widgets/prize_table.dart';
import '../../widgets/section_header.dart';
import '../common/module_router.dart';
import '../rules/rule_detail_page.dart';
import '../trends/trend_chart_page.dart';
import 'history_page.dart';

class LotteryDetailPage extends StatelessWidget {
  const LotteryDetailPage({super.key, required this.draw});

  final LotteryDraw draw;

  @override
  Widget build(BuildContext context) {
    final title = YiqicaiCatalog.shortNames[draw.code] ?? draw.name;
    final prizes = draw.prizes.isNotEmpty ? draw.prizes : YiqicaiCatalog.samplePrizes(draw.code);
    final sample = YiqicaiCatalog.sampleStats(draw.code);

    return Scaffold(
      appBar: AppBar(
        title: Text('$title开奖'),
        bottom: LotterySubBar(
          selectedLabel: title,
          onSelected: (item) {
            if (item.code == null || item.code == draw.code) return;
            // Stay on detail stack; caller pages handle fresh navigation from sub-bar.
          },
        ),
      ),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 28.h),
        children: [
          _HeroCard(draw: draw, title: title, sample: sample),
          SizedBox(height: 12.h),
          _ToolGrid(
            title: title,
            onHistory: () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => HistoryPage(draw: draw)),
              );
            },
            onRules: () {
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => RuleDetailPage(code: draw.code, name: title),
                ),
              );
            },
            onReplay: () => openModule(context, 'replay', '出球回放'),
            onTrend: () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => TrendChartPage(draw: draw)),
              );
            },
            onBoot: () => openModule(context, 'boot', '开机号'),
            onExpert: () => openModule(context, 'expert', '专家推荐'),
          ),
          if (prizes.isNotEmpty) ...[
            SizedBox(height: 16.h),
            const SectionHeader(title: '奖级详情'),
            SizedBox(height: 8.h),
            PrizeTable(prizes: prizes),
            Padding(
              padding: EdgeInsets.only(top: 8.h),
              child: Text(
                '样例奖级展示 · 真实注数/奖金待开奖详情接口补充',
                style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _HeroCard extends StatelessWidget {
  const _HeroCard({
    required this.draw,
    required this.title,
    required this.sample,
  });

  final LotteryDraw draw;
  final String title;
  final ({String first, String pool, String sales})? sample;

  @override
  Widget build(BuildContext context) {
    final schedule = draw.scheduleHint ?? YiqicaiCatalog.schedules[draw.code];
    final first = draw.firstPrizeCount ?? sample?.first ?? '待更新';
    final pool = draw.prizePool ?? sample?.pool ?? '待更新';
    final sales = draw.sales ?? sample?.sales ?? '待更新';
    final isSample = draw.firstPrizeCount == null && sample != null;

    return Container(
      padding: EdgeInsets.fromLTRB(14.w, 14.h, 14.w, 14.h),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(
                title,
                style: TextStyle(fontSize: 17.sp, fontWeight: FontWeight.w800),
              ),
              SizedBox(width: 8.w),
              Container(
                padding: EdgeInsets.symmetric(horizontal: 8.w, vertical: 3.h),
                decoration: BoxDecoration(
                  color: AppColors.primarySoft,
                  borderRadius: BorderRadius.circular(10.r),
                ),
                child: Text(
                  draw.issue,
                  style: TextStyle(
                    fontSize: 11.sp,
                    color: AppColors.primary,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
              const Spacer(),
              NextDrawCountdown(nextDateIso: draw.nextDate),
              if (draw.drawTime.isNotEmpty) ...[
                SizedBox(width: 6.w),
                Flexible(
                  child: Text(
                    draw.drawTime,
                    textAlign: TextAlign.right,
                    style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
                  ),
                ),
              ],
            ],
          ),
          if (draw.drawTime.isNotEmpty) ...[
            SizedBox(height: 6.h),
            Text(
              '开奖时间：${draw.drawTime}',
              style: TextStyle(fontSize: 12.sp, color: AppColors.textSecondary),
            ),
          ],
          if (schedule != null && schedule.isNotEmpty) ...[
            SizedBox(height: 4.h),
            Text(
              schedule,
              style: TextStyle(fontSize: 12.sp, color: AppColors.textSecondary),
            ),
          ],
          SizedBox(height: 16.h),
          Center(
            child: LotteryBallRow(
              numbers: draw.numbers,
              ballSize: draw.numbers.length > 10 ? 28.w : 36.w,
              wrap: draw.numbers.length > 10,
              spacing: 8.w,
            ),
          ),
          SizedBox(height: 16.h),
          Row(
            children: [
              _StatChip(label: '一等奖', value: first),
              SizedBox(width: 8.w),
              _StatChip(label: '奖池', value: pool),
              SizedBox(width: 8.w),
              _StatChip(label: '销量', value: sales),
            ],
          ),
          if (isSample) ...[
            SizedBox(height: 8.h),
            Text(
              '统计为样例展示 · 待详情接口',
              style: TextStyle(fontSize: 10.sp, color: AppColors.textMuted),
            ),
          ],
        ],
      ),
    );
  }
}

class _StatChip extends StatelessWidget {
  const _StatChip({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: EdgeInsets.symmetric(vertical: 10.h),
        decoration: BoxDecoration(
          color: AppColors.tagBg,
          borderRadius: BorderRadius.circular(10.r),
          border: Border.all(color: const Color(0xFFFFD6D6)),
        ),
        child: Column(
          children: [
            Text(
              label,
              style: TextStyle(fontSize: 11.sp, color: AppColors.textSecondary),
            ),
            SizedBox(height: 4.h),
            Text(
              value,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                fontSize: 15.sp,
                fontWeight: FontWeight.w800,
                color: AppColors.primary,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _ToolGrid extends StatelessWidget {
  const _ToolGrid({
    required this.title,
    required this.onHistory,
    required this.onRules,
    required this.onReplay,
    required this.onTrend,
    required this.onBoot,
    required this.onExpert,
  });

  final String title;
  final VoidCallback onHistory;
  final VoidCallback onRules;
  final VoidCallback onReplay;
  final VoidCallback onTrend;
  final VoidCallback onBoot;
  final VoidCallback onExpert;

  @override
  Widget build(BuildContext context) {
    final tools = <(IconData, String, VoidCallback)>[
      (Icons.history, '历史开奖', onHistory),
      (Icons.schedule, '开奖时间', () {}),
      (Icons.menu_book_outlined, '玩法规则', onRules),
      (Icons.percent, '返奖率', () {}),
      (Icons.savings_outlined, '奖池走势', onTrend),
      (Icons.lightbulb_outline, '公式推荐', onExpert),
      (Icons.person_search_outlined, '专家杀号', onExpert),
      (Icons.show_chart, '遗漏走势', onTrend),
      (Icons.whatshot_outlined, '冷热分析', onTrend),
      (Icons.auto_awesome, 'AI选号', () {}),
      (Icons.pin_outlined, '开机号', onBoot),
      (Icons.videocam_outlined, '出球回放', onReplay),
      (Icons.live_tv_outlined, '选号直播', () => openModule(context, 'live', '选号直播')),
      (Icons.notifications_none, '开奖提醒', () {}),
      (Icons.photo_library_outlined, '幸运晒票', () => openModule(context, 'share', '幸运晒票')),
      (Icons.workspace_premium_outlined, '大师方案', () => openModule(context, 'master', '大师方案')),
    ];

    return Container(
      padding: EdgeInsets.fromLTRB(10.w, 12.h, 10.w, 10.h),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '彩种工具箱',
            style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.w800),
          ),
          SizedBox(height: 4.h),
          Text(
            '$title常用工具',
            style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
          ),
          SizedBox(height: 10.h),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: tools.length,
            gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 4,
              mainAxisSpacing: 10.h,
              crossAxisSpacing: 6.w,
              childAspectRatio: 0.9,
            ),
            itemBuilder: (context, index) {
              final t = tools[index];
              return InkWell(
                onTap: t.$3,
                borderRadius: BorderRadius.circular(10.r),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Container(
                      width: 40.w,
                      height: 40.w,
                      decoration: BoxDecoration(
                        color: AppColors.toolBg,
                        borderRadius: BorderRadius.circular(12.r),
                        border: Border.all(color: const Color(0xFFFFD6D6)),
                      ),
                      child: Icon(t.$1, color: AppColors.primary, size: 20.sp),
                    ),
                    SizedBox(height: 6.h),
                    Text(
                      t.$2,
                      textAlign: TextAlign.center,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(fontSize: 11.sp, color: AppColors.textPrimary, fontWeight: FontWeight.w500),
                    ),
                  ],
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}
