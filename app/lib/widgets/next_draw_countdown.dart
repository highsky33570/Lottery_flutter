import 'dart:async';

import 'package:flutter_screenutil/flutter_screenutil.dart';
import 'package:material_ui/material_ui.dart';

import '../core/theme/app_colors.dart';

/// Live second-by-second countdown to [nextDateIso] (ISO-8601).
class NextDrawCountdown extends StatefulWidget {
  const NextDrawCountdown({
    super.key,
    required this.nextDateIso,
    this.compact = false,
  });

  final String? nextDateIso;
  final bool compact;

  @override
  State<NextDrawCountdown> createState() => _NextDrawCountdownState();
}

class _NextDrawCountdownState extends State<NextDrawCountdown> {
  Timer? _timer;
  Duration _remaining = Duration.zero;
  bool _valid = false;

  @override
  void initState() {
    super.initState();
    _recompute();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) => _recompute());
  }

  @override
  void didUpdateWidget(covariant NextDrawCountdown oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.nextDateIso != widget.nextDateIso) {
      _recompute();
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  void _recompute() {
    final raw = widget.nextDateIso?.trim();
    final target = raw == null || raw.isEmpty ? null : DateTime.tryParse(raw);
    if (target == null) {
      if (!_valid && _remaining == Duration.zero) return;
      setState(() {
        _valid = false;
        _remaining = Duration.zero;
      });
      return;
    }
    final diff = target.difference(DateTime.now());
    final next = diff.isNegative ? Duration.zero : diff;
    if (next == _remaining && _valid) return;
    setState(() {
      _valid = true;
      _remaining = next;
    });
  }

  String get _label {
    if (!_valid) return '';
    if (_remaining == Duration.zero) return '开奖中…';
    final total = _remaining.inSeconds;
    final h = total ~/ 3600;
    final m = (total % 3600) ~/ 60;
    final s = total % 60;
    final clock =
        '${h.toString().padLeft(2, '0')}:${m.toString().padLeft(2, '0')}:${s.toString().padLeft(2, '0')}';
    return widget.compact ? clock : '距下期 $clock';
  }

  @override
  Widget build(BuildContext context) {
    if (!_valid) return const SizedBox.shrink();
    final drawing = _remaining == Duration.zero;
    return Container(
      padding: EdgeInsets.symmetric(horizontal: 8.w, vertical: 3.h),
      decoration: BoxDecoration(
        color: drawing ? const Color(0xFFFFF1E8) : AppColors.primarySoft,
        borderRadius: BorderRadius.circular(8.r),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            drawing ? Icons.flash_on_rounded : Icons.timer_outlined,
            size: 13.sp,
            color: drawing ? const Color(0xFFE85D04) : AppColors.primary,
          ),
          SizedBox(width: 4.w),
          Text(
            _label,
            style: TextStyle(
              fontSize: 12.sp,
              fontWeight: FontWeight.w700,
              fontFeatures: const [FontFeature.tabularFigures()],
              color: drawing ? const Color(0xFFE85D04) : AppColors.primary,
            ),
          ),
        ],
      ),
    );
  }
}
