import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../core/theme/app_colors.dart';
import '../data/catalog/yiqicai_catalog.dart';

class LotterySubBarItem {
  const LotterySubBarItem({required this.label, this.code});

  final String label;
  final String? code;
}

/// Red lottery category bar (一起彩 secondary nav → mobile).
class LotterySubBar extends StatelessWidget implements PreferredSizeWidget {
  const LotterySubBar({
    super.key,
    this.items = defaultItems,
    this.selectedLabel,
    this.onSelected,
    this.height,
  });

  /// Top bar — 六合彩 first (client priority), mainland games after.
  static const defaultItems = <LotterySubBarItem>[
    LotterySubBarItem(label: '香港六合彩', code: 'HK6'),
    LotterySubBarItem(label: '澳门六合彩', code: 'MOLHC'),
    LotterySubBarItem(label: '新澳门六合彩', code: 'NMOLHC'),
    LotterySubBarItem(label: '极速六合彩', code: 'JISULHC'),
    LotterySubBarItem(label: 'Hi六合彩', code: 'HELLHC'),
    LotterySubBarItem(label: '双色球', code: 'FCSSQ'),
    LotterySubBarItem(label: '大乐透', code: 'CJDLT'),
    LotterySubBarItem(label: '福彩3D', code: 'FC3D'),
  ];

  final List<LotterySubBarItem> items;
  final String? selectedLabel;
  final ValueChanged<LotterySubBarItem>? onSelected;
  final double? height;

  @override
  Size get preferredSize => Size.fromHeight(height ?? 40.h);

  @override
  Widget build(BuildContext context) {
    final h = height ?? 40.h;
    return Container(
      height: h,
      width: double.infinity,
      color: AppColors.subBarRed,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: EdgeInsets.symmetric(horizontal: 10.w),
        itemCount: items.length,
        separatorBuilder: (_, _) => SizedBox(width: 4.w),
        itemBuilder: (context, index) {
          final item = items[index];
          final selected = selectedLabel == item.label;
          return GestureDetector(
            onTap: onSelected == null ? null : () => onSelected!(item),
            behavior: HitTestBehavior.opaque,
            child: Container(
              alignment: Alignment.center,
              padding: EdgeInsets.symmetric(horizontal: 10.w),
              decoration: selected
                  ? BoxDecoration(
                      border: Border(
                        bottom: BorderSide(color: Colors.white, width: 2.5.h),
                      ),
                    )
                  : null,
              child: Text(
                item.label,
                style: TextStyle(
                  color: Colors.white.withValues(alpha: selected ? 1 : 0.92),
                  fontSize: 13.sp,
                  fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  /// Convenience: 六合彩 first, then traditional national codes.
  static List<LotterySubBarItem> fromCatalog() {
    final codes = [
      ...YiqicaiCatalog.markSixCodes,
      ...YiqicaiCatalog.nationalCodes,
    ];
    return [
      for (final code in codes)
        LotterySubBarItem(
          label: YiqicaiCatalog.shortNames[code] ?? code,
          code: code,
        ),
    ];
  }
}
