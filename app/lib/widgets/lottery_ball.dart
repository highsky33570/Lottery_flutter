import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../core/theme/app_colors.dart';
import '../data/models/lottery_models.dart';

class LotteryBall extends StatelessWidget {
  const LotteryBall({
    super.key,
    required this.number,
    this.size,
  });

  final LotteryBallNumber number;
  final double? size;

  @override
  Widget build(BuildContext context) {
    final dim = size ?? 32.w;
    final bg = number.color == BallColor.blue ? AppColors.ballBlue : AppColors.ballRed;
    final digits = number.value.length;

    return Container(
      width: dim,
      height: dim,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            Color.lerp(bg, Colors.white, 0.22)!,
            bg,
            Color.lerp(bg, Colors.black, 0.12)!,
          ],
          stops: const [0, 0.5, 1],
        ),
        border: Border.all(
          color: Colors.white.withValues(alpha: 0.35),
          width: 0.8,
        ),
        boxShadow: [
          BoxShadow(
            color: bg.withValues(alpha: 0.32),
            blurRadius: 4,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Text(
        number.value,
        style: TextStyle(
          color: Colors.white,
          fontSize: (dim * (digits >= 2 ? 0.36 : 0.42)).clamp(11, 16),
          fontWeight: FontWeight.w800,
          height: 1,
          letterSpacing: digits >= 2 ? -0.4 : 0,
          shadows: const [
            Shadow(color: Colors.black26, blurRadius: 1, offset: Offset(0, 0.5)),
          ],
        ),
      ),
    );
  }
}

class LotteryBallRow extends StatelessWidget {
  const LotteryBallRow({
    super.key,
    required this.numbers,
    this.ballSize,
    this.spacing,
    this.wrap = true,
  });

  final List<LotteryBallNumber> numbers;
  final double? ballSize;
  final double? spacing;
  final bool wrap;

  @override
  Widget build(BuildContext context) {
    final gap = spacing ?? 7.w;

    if (wrap) {
      return Wrap(
        spacing: gap,
        runSpacing: gap,
        children: [
          for (final n in numbers) LotteryBall(number: n, size: ballSize),
        ],
      );
    }

    final children = <Widget>[];
    for (var i = 0; i < numbers.length; i++) {
      final n = numbers[i];
      if (i > 0) {
        final prevBlue = numbers[i - 1].color == BallColor.blue;
        final curBlue = n.color == BallColor.blue;
        children.add(SizedBox(width: (!prevBlue && curBlue) ? gap * 2 : gap));
      }
      children.add(LotteryBall(number: n, size: ballSize));
    }

    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(children: children),
    );
  }
}
