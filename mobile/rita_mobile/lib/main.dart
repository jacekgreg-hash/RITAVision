import 'package:flutter/material.dart';
import 'screens/home_screen.dart';

void main() {
  runApp(const RITAApp());
}

class RITAApp extends StatelessWidget {
  const RITAApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'RITA Vision Mobile',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1E88E5), // Bleu RITA
          primary: const Color(0xFF1E88E5),
          secondary: const Color(0xFFFFC107), // Ambre pour les warnings
        ),
        useMaterial3: true,
        appBarTheme: const AppBarTheme(
          centerTitle: true,
          elevation: 4,
        ),
        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8),
            ),
          ),
        ),
      ),
      debugShowCheckedModeBanner: false,
      home: const HomeScreen(),
    );
  }
}
