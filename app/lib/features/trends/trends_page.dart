import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/lottery_sub_bar.dart';
import '../../widgets/segment_toggle.dart';
import 'trend_chart_page.dart';

class TrendsPage extends StatefulWidget {
  const TrendsPage({super.key});

  @override
  State<TrendsPage> createState() => _TrendsPageState();
}

class _TrendsPageState extends State<TrendsPage> {
  bool _national = true;
  String _selectedSub = '香港六合彩';

  void _openChart(LotteryDraw draw, [String tool = '基本走势']) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => TrendChartPage(draw: draw, initialTool: tool),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final repo = LotteryRepository.instance;
    final draws = _national ? repo.nationalLatest() : repo.localLatest();

    return Scaffold(
      appBar: AppBar(
        title: const Text('走势图'),
        bottom: LotterySubBar(
          selectedLabel: _selectedSub,
          onSelected: (item) {
            setState(() => _selectedSub = item.label);
            if (item.code == null) return;
            final match = draws.where((d) => d.code == item.code).toList();
            final draw = match.isNotEmpty ? match.first : repo.findByChipName(item.label);
            if (draw != null) _openChart(draw);
          },
        ),
      ),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 10.h, 12.w, 24.h),
        children: [
          SegmentToggle(
            leftLabel: '全国彩',
            rightLabel: '地方彩',
            isLeftSelected: _national,
            onChanged: (v) => setState(() => _national = v),
          ),
          SizedBox(height: 12.h),
          ...draws.map((draw) {
            final name = YiqicaiCatalog.shortNames[draw.code] ?? draw.name;
            final tools = YiqicaiCatalog.trendTools(draw.code);
            return Padding(
              padding: EdgeInsets.only(bottom: 10.h),
              child: Container(
                padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 10.h),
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
                        Text(name, style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.w700)),
                        const Spacer(),
                        InkWell(
                          onTap: () => _openChart(draw),
                          child: Text(
                            '进入 >',
                            style: TextStyle(
                              fontSize: 12.sp,
                              color: AppColors.primary,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ],
                    ),
                    SizedBox(height: 10.h),
                    Wrap(
                      spacing: 8.w,
                      runSpacing: 8.h,
                      children: tools.map((title) {
                        return InkWell(
                          onTap: () => _openChart(draw, title),
                          borderRadius: BorderRadius.circular(6.r),
                          child: Container(
                            width: (1.sw - 24.w - 24.w - 24.w) / 4,
                            padding: EdgeInsets.symmetric(vertical: 8.h),
                            alignment: Alignment.center,
                            decoration: BoxDecoration(
                              color: AppColors.toolBg,
                              borderRadius: BorderRadius.circular(6.r),
                              border: Border.all(color: const Color(0xFFFFD6D6)),
                            ),
                            child: Text(
                              title,
                              textAlign: TextAlign.center,
                              style: TextStyle(
                                fontSize: 11.sp,
                                color: AppColors.primary,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          ),
                        );
                      }).toList(),
                    ),
                  ],
                ),
              ),
            );
          }),
        ],
      ),
    );
  }
}
