import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../core/theme/app_colors.dart';
import '../data/models/lottery_models.dart';
import 'lottery_ball.dart';
import 'next_draw_countdown.dart';

class DrawResultCard extends StatelessWidget {
  const DrawResultCard({
    super.key,
    required this.draw,
    this.onTap,
    this.onHistory,
    this.onDetail,
    this.onTrend,
    this.onRules,
    this.showActions = true,
  });

  final LotteryDraw draw;
  final VoidCallback? onTap;
  final VoidCallback? onHistory;
  final VoidCallback? onDetail;
  final VoidCallback? onTrend;
  final VoidCallback? onRules;
  final bool showActions;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: AppColors.card,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(12.r),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(12.r),
          child: Padding(
            padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 6.h),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 3.w,
                      height: 14.h,
                      decoration: BoxDecoration(
                        color: AppColors.primary,
                        borderRadius: BorderRadius.circular(2.r),
                      ),
                    ),
                    SizedBox(width: 7.w),
                    Expanded(
                      child: Text(
                        draw.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 15.sp,
                          fontWeight: FontWeight.w800,
                          color: AppColors.textPrimary,
                        ),
                      ),
                    ),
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
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ],
                ),
                SizedBox(height: 4.h),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Expanded(
                      child: Text(
                        draw.drawTime.isEmpty
                            ? (draw.groupName.isEmpty ? '' : draw.groupName)
                            : '开奖时间：${draw.drawTime}',
                        style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
                      ),
                    ),
                    NextDrawCountdown(nextDateIso: draw.nextDate),
                  ],
                ),
                if (draw.scheduleHint != null && draw.scheduleHint!.isNotEmpty) ...[
                  SizedBox(height: 2.h),
                  Text(
                    draw.scheduleHint!,
                    style: TextStyle(fontSize: 11.sp, color: AppColors.textSecondary),
                  ),
                ],
                SizedBox(height: 10.h),
                LotteryBallRow(
                  numbers: draw.numbers,
                  wrap: draw.numbers.length > 10,
                  ballSize: draw.numbers.length > 10 ? 26.w : 30.w,
                ),
                if (showActions) ...[
                  SizedBox(height: 10.h),
                  Divider(height: 1.h, color: AppColors.border),
                  SizedBox(
                    height: 36.h,
                    child: Row(
                      children: [
                        _ActionLink(label: '详情', onTap: onDetail ?? onTap),
                        _vDiv(),
                        _ActionLink(label: '历史开奖', onTap: onHistory),
                        _vDiv(),
                        _ActionLink(label: '走势图', onTap: onTrend),
                        _vDiv(),
                        _ActionLink(label: '玩法规则', onTap: onRules),
                      ],
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _vDiv() {
    return Container(
      width: 1,
      height: 14.h,
      color: AppColors.border,
    );
  }
}

class _ActionLink extends StatelessWidget {
  const _ActionLink({required this.label, this.onTap});

  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: InkWell(
        onTap: onTap,
        child: Center(
          child: Text(
            label,
            style: TextStyle(
              fontSize: 12.sp,
              color: AppColors.primary,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ),
    );
  }
}
