import 'package:flutter_test/flutter_test.dart';
import 'package:cn_lottery/data/repositories/lottery_repository.dart';
import 'package:cn_lottery/main.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('App boots to home shell with scraped fixtures', (tester) async {
    await LotteryRepository.instance.init();
    await tester.pumpWidget(const CnLotteryApp());
    await tester.pump(); // ScreenUtil first frame
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('最新开奖'), findsOneWidget);
    expect(find.text('首页'), findsOneWidget);
    expect(find.text('开奖'), findsWidgets);
    expect(find.textContaining('双色球'), findsWidgets);
  });
}
