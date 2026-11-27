import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../core/theme/app_colors.dart';
import '../data/models/lottery_models.dart';

class PrizeTable extends StatelessWidget {
  const PrizeTable({super.key, required this.prizes});

  final List<PrizeTier> prizes;

  @override
  Widget build(BuildContext context) {
    if (prizes.isEmpty) {
      return Padding(
        padding: EdgeInsets.symmetric(vertical: 16.h),
        child: Text(
          '暂无奖级详情',
          style: TextStyle(fontSize: 13.sp, color: AppColors.textMuted),
        ),
      );
    }

    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12.r),
        border: Border.all(color: AppColors.border),
        boxShadow: AppColors.cardShadow,
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        children: [
          _Header(),
          for (var i = 0; i < prizes.length; i++)
            _Row(tier: prizes[i], zebra: i.isOdd),
        ],
      ),
    );
  }
}

class _Header extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.symmetric(horizontal: 10.w, vertical: 10.h),
      color: const Color(0xFFF7F7F7),
      child: Row(
        children: [
          _cell('奖项', flex: 3, bold: true),
          _cell('中奖条件', flex: 3, bold: true),
          _cell('注数', flex: 2, bold: true, align: TextAlign.right),
          _cell('单注奖金', flex: 3, bold: true, align: TextAlign.right),
        ],
      ),
    );
  }
}

class _Row extends StatelessWidget {
  const _Row({required this.tier, required this.zebra});

  final PrizeTier tier;
  final bool zebra;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: EdgeInsets.symmetric(horizontal: 10.w, vertical: 10.h),
      color: zebra ? const Color(0xFFFAFAFA) : Colors.white,
      child: Row(
        children: [
          _cell(tier.name, flex: 3, bold: true),
          _cell(tier.condition, flex: 3, color: AppColors.textSecondary),
          _cell(tier.winners, flex: 2, align: TextAlign.right),
          _cell(
            tier.amount,
            flex: 3,
            align: TextAlign.right,
            color: AppColors.primary,
            bold: true,
          ),
        ],
      ),
    );
  }
}

Widget _cell(
  String text, {
  required int flex,
  bool bold = false,
  TextAlign align = TextAlign.left,
  Color? color,
}) {
  return Expanded(
    flex: flex,
    child: Text(
      text,
      textAlign: align,
      maxLines: 2,
      overflow: TextOverflow.ellipsis,
      style: TextStyle(
        fontSize: 11.sp,
        height: 1.25,
        fontWeight: bold ? FontWeight.w700 : FontWeight.w400,
        color: color ?? AppColors.textPrimary,
      ),
    ),
  );
}
