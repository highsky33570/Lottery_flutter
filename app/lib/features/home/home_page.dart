import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/draw_result_card.dart';
import '../../widgets/lottery_sub_bar.dart';
import '../../widgets/section_header.dart';
import '../common/module_router.dart';
import '../common/placeholder_page.dart';
import '../results/history_page.dart';
import '../results/lottery_detail_page.dart';
import '../rules/rules_page.dart';
import '../shell/shell_tab_scope.dart';
import '../trends/trend_chart_page.dart';

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  String _selectedSub = '香港六合彩';

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: LotteryRepository.instance,
      builder: (context, _) {
        final repo = LotteryRepository.instance;
        final draws = repo.featuredLatest(limit: 8);
        final news = repo.news;
        return _buildScaffold(context, repo, draws, news);
      },
    );
  }

  Widget _buildScaffold(
    BuildContext context,
    LotteryRepository repo,
    List<LotteryDraw> draws,
    List<NewsItem> news,
  ) {
    return Scaffold(
      appBar: AppBar(
        title: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              '一起',
              style: TextStyle(
                color: AppColors.primary,
                fontSize: 20.sp,
                fontWeight: FontWeight.w800,
              ),
            ),
            Text(
              '开奖',
              style: TextStyle(
                color: AppColors.textPrimary,
                fontSize: 20.sp,
                fontWeight: FontWeight.w800,
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            onPressed: () async {
              final messenger = ScaffoldMessenger.of(context);
              await LotteryRepository.instance.reload();
              if (!mounted) return;
              setState(() {});
              final remote = LotteryRepository.instance.dataSource == DataSourceKind.remote;
              messenger.showSnackBar(
                SnackBar(
                  content: Text(remote ? '已从接口刷新' : '接口不可用，已使用本地数据'),
                  duration: const Duration(seconds: 2),
                ),
              );
            },
            icon: Icon(Icons.refresh, size: 22.sp, color: AppColors.textSecondary),
            tooltip: '刷新',
          ),
        ],
        bottom: LotterySubBar(
          selectedLabel: _selectedSub,
          onSelected: (item) {
            setState(() => _selectedSub = item.label);
            if (item.code == null) {
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => PlaceholderPage(
                    title: item.label,
                    subtitle: '该彩种数据尚未接入',
                  ),
                ),
              );
              return;
            }
            final enriched = repo.findByChipName(item.label) ??
                () {
                  final code = item.code;
                  if (code == null) return null;
                  return repo.markSixLatest().where((d) => d.code == code).firstOrNull ??
                      repo.nationalLatest().where((d) => d.code == code).firstOrNull ??
                      repo.latestByCode(code);
                }();
            if (enriched != null) {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => LotteryDetailPage(draw: enriched)),
              );
            }
          },
        ),
      ),
      body: RefreshIndicator(
        color: AppColors.primary,
        onRefresh: () async {
          await LotteryRepository.instance.reload();
          if (mounted) setState(() {});
        },
        child: ListView(
          padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 24.h),
          children: [
            _PromoStrip(
              onTap: () {
                if (draws.isNotEmpty) _openDetail(draws.first);
              },
            ),
            SizedBox(height: 14.h),
            SectionHeader(
              title: '最新开奖',
              trailing: '更多 >',
              onTrailingTap: () => ShellTabScope.go(context, 1),
            ),
            SizedBox(height: 10.h),
            ...draws.map(
              (draw) => Padding(
                padding: EdgeInsets.only(bottom: 10.h),
                child: DrawResultCard(
                  draw: draw,
                  onTap: () => _openDetail(draw),
                  onDetail: () => _openDetail(draw),
                  onHistory: () => _openHistory(draw),
                  onTrend: () => _openTrend(draw),
                  onRules: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(builder: (_) => const RulesPage()),
                    );
                  },
                ),
              ),
            ),
            SizedBox(height: 8.h),
            const SectionHeader(title: '功能入口'),
            SizedBox(height: 10.h),
            _ModuleGrid(
              onTap: (entry) => openModule(context, entry.id, entry.title),
            ),
            if (news.isNotEmpty) ...[
              SizedBox(height: 14.h),
              const SectionHeader(title: '资讯速览'),
              SizedBox(height: 10.h),
              _NewsCard(items: news.map((n) => n.title).toList()),
            ],
          ],
        ),
      ),
    );
  }

  void _openDetail(LotteryDraw draw) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => LotteryDetailPage(draw: draw)),
    );
  }

  void _openHistory(LotteryDraw draw) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => HistoryPage(draw: draw)),
    );
  }

  void _openTrend(LotteryDraw draw) {
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => TrendChartPage(draw: draw)),
    );
  }
}

class _PromoStrip extends StatelessWidget {
  const _PromoStrip({required this.onTap});

  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12.r),
        child: Ink(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12.r),
            gradient: const LinearGradient(
              colors: [Color(0xFFE60012), Color(0xFFFF6B6B)],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
            boxShadow: AppColors.cardShadow,
          ),
          child: Padding(
            padding: EdgeInsets.symmetric(horizontal: 16.w, vertical: 16.h),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '今日开奖速览',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 17.sp,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      SizedBox(height: 4.h),
                      Text(
                        '全国彩最新结果 · 点击查看详情',
                        style: TextStyle(color: Colors.white70, fontSize: 12.sp),
                      ),
                    ],
                  ),
                ),
                Icon(Icons.chevron_right, color: Colors.white, size: 26.sp),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ModuleGrid extends StatelessWidget {
  const _ModuleGrid({required this.onTap});

  final ValueChanged<ModuleEntry> onTap;

  @override
  Widget build(BuildContext context) {
    final entries = YiqicaiCatalog.moduleEntries;
    return Container(
      padding: EdgeInsets.fromLTRB(8.w, 12.h, 8.w, 8.h),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      child: GridView.builder(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        itemCount: entries.length,
        gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 4,
          mainAxisSpacing: 8.h,
          crossAxisSpacing: 4.w,
          childAspectRatio: 0.92,
        ),
        itemBuilder: (context, index) {
          final e = entries[index];
          return InkWell(
            onTap: () => onTap(e),
            borderRadius: BorderRadius.circular(8.r),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  width: 42.w,
                  height: 42.w,
                  decoration: BoxDecoration(
                    color: AppColors.toolBg,
                    borderRadius: BorderRadius.circular(12.r),
                    border: Border.all(color: const Color(0xFFFFD6D6)),
                  ),
                  child: Icon(e.icon, color: AppColors.primary, size: 20.sp),
                ),
                SizedBox(height: 6.h),
                Text(
                  e.title,
                  style: TextStyle(fontSize: 11.sp, color: AppColors.textPrimary, fontWeight: FontWeight.w500),
                ),
                if (!e.ready)
                  Text(
                    '即将上线',
                    style: TextStyle(fontSize: 9.sp, color: AppColors.textMuted),
                  ),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _NewsCard extends StatelessWidget {
  const _NewsCard({required this.items});

  final List<String> items;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.symmetric(horizontal: 12.w, vertical: 4.h),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      child: Column(
        children: [
          for (var i = 0; i < items.length; i++) ...[
            if (i > 0) Divider(height: 1.h, color: AppColors.border),
            Padding(
              padding: EdgeInsets.symmetric(vertical: 10.h),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    margin: EdgeInsets.only(top: 5.h),
                    width: 5.w,
                    height: 5.w,
                    decoration: const BoxDecoration(
                      color: AppColors.primary,
                      shape: BoxShape.circle,
                    ),
                  ),
                  SizedBox(width: 8.w),
                  Expanded(
                    child: Text(items[i], style: TextStyle(fontSize: 13.sp, height: 1.35)),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}
