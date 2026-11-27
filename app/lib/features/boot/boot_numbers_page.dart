import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/lottery_ball.dart';
import '../results/lottery_detail_page.dart';

/// 开机号 — derived from latest scrape draws (yiqicai-style list).
class BootNumbersPage extends StatelessWidget {
  const BootNumbersPage({super.key});

  @override
  Widget build(BuildContext context) {
    final draws = LotteryRepository.instance.nationalLatest();

    return Scaffold(
      appBar: AppBar(title: const Text('开机号')),
      body: ListView.separated(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 24.h),
        itemCount: draws.length,
        separatorBuilder: (_, _) => SizedBox(height: 10.h),
        itemBuilder: (context, index) {
          final draw = draws[index];
          final name = YiqicaiCatalog.shortNames[draw.code] ?? draw.name;
          return Material(
            color: Colors.white,
            borderRadius: BorderRadius.circular(12.r),
            child: InkWell(
              borderRadius: BorderRadius.circular(12.r),
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => LotteryDetailPage(draw: draw)),
                );
              },
              child: Container(
                padding: EdgeInsets.all(12.w),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(12.r),
                  border: Border.all(color: AppColors.border),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Text(name, style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.w700)),
                        const Spacer(),
                        Text(draw.issue, style: TextStyle(fontSize: 12.sp, color: AppColors.textSecondary)),
                      ],
                    ),
                    SizedBox(height: 4.h),
                    Text(draw.drawTime, style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted)),
                    SizedBox(height: 10.h),
                    LotteryBallRow(
                      numbers: draw.numbers,
                      wrap: draw.numbers.length > 10,
                      ballSize: draw.numbers.length > 10 ? 26.w : 30.w,
                    ),
                    SizedBox(height: 8.h),
                    Align(
                      alignment: Alignment.centerRight,
                      child: Text(
                        '详情 >',
                        style: TextStyle(fontSize: 12.sp, color: AppColors.ballBlue, fontWeight: FontWeight.w600),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}
