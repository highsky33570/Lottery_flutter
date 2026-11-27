import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/draw_result_card.dart';
import '../../widgets/lottery_sub_bar.dart';
import '../../widgets/segment_toggle.dart';
import '../rules/rules_page.dart';
import '../trends/trend_chart_page.dart';
import 'history_page.dart';
import 'lottery_detail_page.dart';

class ResultsPage extends StatefulWidget {
  const ResultsPage({super.key});

  @override
  State<ResultsPage> createState() => _ResultsPageState();
}

class _ResultsPageState extends State<ResultsPage> {
  bool _national = true;
  String _selectedSub = '香港六合彩';

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: LotteryRepository.instance,
      builder: (context, _) => _buildBody(context),
    );
  }

  Widget _buildBody(BuildContext context) {
    final repo = LotteryRepository.instance;
    final draws = _national ? repo.nationalLatest() : repo.localLatest();

    return Scaffold(
      appBar: AppBar(
        title: const Text('开奖公告'),
        bottom: LotterySubBar(
          selectedLabel: _selectedSub,
          onSelected: (item) {
            setState(() => _selectedSub = item.label);
            if (item.code == null) return;
            final match = draws.where((d) => d.code == item.code).toList();
            if (match.isNotEmpty) {
              _openDetail(match.first);
            } else {
              final d = repo.findByChipName(item.label);
              if (d != null) _openDetail(d);
            }
          },
        ),
      ),
      body: Column(
        children: [
          Padding(
            padding: EdgeInsets.fromLTRB(12.w, 10.h, 12.w, 8.h),
            child: SegmentToggle(
              leftLabel: '全国彩',
              rightLabel: '地方彩',
              isLeftSelected: _national,
              onChanged: (v) => setState(() => _national = v),
            ),
          ),
          Expanded(
            child: draws.isEmpty
                ? Center(
                    child: Text(
                      '暂无开奖数据',
                      style: TextStyle(fontSize: 13.sp, color: AppColors.textMuted),
                    ),
                  )
                : ListView.separated(
                    padding: EdgeInsets.fromLTRB(12.w, 4.h, 12.w, 24.h),
                    itemCount: draws.length + 1,
                    separatorBuilder: (_, _) => SizedBox(height: 10.h),
                    itemBuilder: (context, index) {
                      if (index == 0) {
                        return Text(
                          _national ? '全国彩开奖公告' : '地方彩开奖公告',
                          style: TextStyle(
                            fontSize: 13.sp,
                            color: AppColors.textSecondary,
                            fontWeight: FontWeight.w600,
                          ),
                        );
                      }
                      final draw = draws[index - 1];
                      return DrawResultCard(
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
                      );
                    },
                  ),
          ),
        ],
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
