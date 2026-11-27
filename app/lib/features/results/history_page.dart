import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/lottery_ball.dart';

class HistoryPage extends StatefulWidget {
  const HistoryPage({super.key, required this.draw});

  final LotteryDraw draw;

  @override
  State<HistoryPage> createState() => _HistoryPageState();
}

class _HistoryPageState extends State<HistoryPage> {
  late final Future<List<LotteryDraw>> _future;

  @override
  void initState() {
    super.initState();
    _future = LotteryRepository.instance.historyForAsync(widget.draw.code);
  }

  @override
  Widget build(BuildContext context) {
    final title = YiqicaiCatalog.shortNames[widget.draw.code] ?? widget.draw.name;

    return Scaffold(
      appBar: AppBar(title: Text('$title历史开奖')),
      body: FutureBuilder<List<LotteryDraw>>(
        future: _future,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done) {
            return const Center(
              child: CircularProgressIndicator(color: AppColors.primary),
            );
          }
          if (snap.hasError) {
            return Center(
              child: Text(
                '加载失败',
                style: TextStyle(fontSize: 13.sp, color: AppColors.textMuted),
              ),
            );
          }
          final history = snap.data ?? const [];
          if (history.isEmpty) {
            return Center(
              child: Text(
                '暂无历史数据',
                style: TextStyle(fontSize: 13.sp, color: AppColors.textMuted),
              ),
            );
          }
          return ListView.separated(
            padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 24.h),
            itemCount: history.length,
            separatorBuilder: (_, _) => SizedBox(height: 8.h),
            itemBuilder: (context, index) {
              final item = history[index];
              final latest = index == 0;
              return Container(
                padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 12.h),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12.r),
                  border: Border.all(
                    color: latest ? AppColors.primary.withValues(alpha: 0.35) : AppColors.border,
                  ),
                  boxShadow: AppColors.cardShadow,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Text(
                          item.issue,
                          style: TextStyle(fontSize: 14.sp, fontWeight: FontWeight.w800),
                        ),
                        if (latest) ...[
                          SizedBox(width: 6.w),
                          Container(
                            padding: EdgeInsets.symmetric(horizontal: 6.w, vertical: 2.h),
                            decoration: BoxDecoration(
                              color: AppColors.primary,
                              borderRadius: BorderRadius.circular(8.r),
                            ),
                            child: Text(
                              '最新',
                              style: TextStyle(fontSize: 10.sp, color: Colors.white, fontWeight: FontWeight.w700),
                            ),
                          ),
                        ],
                        const Spacer(),
                        Text(
                          item.drawTime,
                          style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
                        ),
                      ],
                    ),
                    SizedBox(height: 10.h),
                    LotteryBallRow(
                      numbers: item.numbers,
                      wrap: item.numbers.length > 10,
                      ballSize: item.numbers.length > 10 ? 26.w : 30.w,
                    ),
                  ],
                ),
              );
            },
          );
        },
      ),
    );
  }
}
