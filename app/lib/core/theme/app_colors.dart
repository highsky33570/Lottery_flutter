import 'package:material_ui/material_ui.dart';

/// Design tokens adapted from yiqicai.com (mobile APP, not desktop clone).
abstract final class AppColors {
  static const Color primary = Color(0xFFE60012);
  static const Color primaryDark = Color(0xFFC40010);
  static const Color primarySoft = Color(0xFFFFEBEE);
  static const Color ballRed = Color(0xFFE53935);
  static const Color ballBlue = Color(0xFF1E88E5);
  static const Color pageBg = Color(0xFFF5F5F5);
  static const Color card = Colors.white;
  static const Color border = Color(0xFFEEEEEE);
  static const Color borderDark = Color(0xFFE0E0E0);
  static const Color textPrimary = Color(0xFF222222);
  static const Color textSecondary = Color(0xFF666666);
  static const Color textMuted = Color(0xFF999999);
  static const Color tagBg = Color(0xFFFFF0F0);
  static const Color toolBg = Color(0xFFFFF5F5);
  static const Color success = Color(0xFF2E7D32);
  static const Color linkBlue = Color(0xFF1E88E5);
  static const Color subBarRed = Color(0xFFE60012);

  static List<BoxShadow> get cardShadow => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.04),
          blurRadius: 10,
          offset: const Offset(0, 2),
        ),
      ];

  static List<BoxShadow> get appBarShadow => [
        BoxShadow(
          color: Colors.black.withValues(alpha: 0.06),
          blurRadius: 8,
          offset: const Offset(0, 2),
        ),
      ];
}
