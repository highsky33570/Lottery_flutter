import '../repositories/lottery_repository.dart';

/// @Deprecated Prefer [LotteryRepository]. Kept as a thin alias during migration.
abstract final class MockData {
  static LotteryRepository get repo => LotteryRepository.instance;
}
