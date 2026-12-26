/* 
    Test your implementation with some example test cases here.
    Feel free to modify this file.
*/

#include "manager.h"
#include <iostream>
#include <exception>

int main() {
    ReservationManager reservationManager;

    std::cout << "=== 1. Adding Reservations ===" << std::endl;

    // Adding reservations
    try {
        reservationManager.add_reservation(new BusReservation("John Doe", 1001, "2025-08-30", "Seoul", "Busan", "BUS001", "A12", 3));
        reservationManager.add_reservation(new TrainReservation("Jane Smith", 1002, "2025-09-01", "Seoul", "Daegu", "KTX101", 1, "1A", "First Class"));
        reservationManager.add_reservation(new FlightReservation("Mike Johnson", 1003, "2025-09-05", "Seoul", "Tokyo", "KE001", "A", "12F", true));
        reservationManager.add_reservation(new BusReservation("Alice Brown", 1004, "2025-08-28", "Busan", "Gwangju", "BUS002", "B05", 2));

        // Attempt to add a duplicate reservation
        reservationManager.add_reservation(new BusReservation("John Doe", 1001, "2025-08-30", "Seoul", "Busan", "BUS001", "A12", 3));  // This should throw an exception
    }
    catch (const DuplicateReservation& e) {
        std::cout << "Exception caught: " << e.what() << std::endl;
        e.getInfo();  // Print the reservation info directly
    }

    std::cout << "\n=== 2. Print All Reservations ===" << std::endl;
    std::cout << "\nAll reservations:" << std::endl;
    reservationManager.print_all();

    // Test the compare_reservation function
    std::cout << "\n=== 3. Testing compare_reservation function ===" << std::endl;
    if (reservationManager.compare_reservation(1, TrainReservation("Jane Smith", 1002, "2025-09-01", "Seoul", "Daegu", "KTX101", 1, "1A", "First Class"))) {
        std::cout << "Reservation at index 1 matches the specified reservation." << std::endl;
    } else {
        std::cout << "Reservation at index 1 does not match the specified reservation." << std::endl;
    }

    // Find a reservation
    std::cout << "\n=== 4. Find a Reservation ===" << std::endl;
    Reservation* foundReservation = reservationManager.find_reservation(FlightReservation("Mike Johnson", 1003, "2025-09-05", "Seoul", "Tokyo", "KE001", "A", "12F", true));
    if (foundReservation != nullptr) {
        std::cout << "\nFound reservation:" << std::endl;
        foundReservation->getInfo();
    } else {
        std::cout << "\nReservation not found." << std::endl;
    }

    // Test reservation not found
    std::cout << "\n=== 5. Test Reservation not Found ===" << std::endl;
    BusReservation notFoundBus("Unknown", 9999, "2025-12-25", "Unknown", "Unknown", "UNKNOWN", "XX", 0);
    Reservation* notFound = reservationManager.find_reservation(notFoundBus);
    if (notFound == nullptr) {
        std::cout << "\nCorrectly returned nullptr for non-existent reservation." << std::endl;
    }

    // Compare reservations by date
    std::cout << "\n=== 6. Compare Reservation by Date ===" << std::endl;
    BusReservation* earlierBus = new BusReservation("Early Bird", 3001, "2025-08-25", "Seoul", "Incheon", "BUS100", "C01", 1);
    BusReservation* laterBus = new BusReservation("Late Comer", 3002, "2025-09-15", "Seoul", "Incheon", "BUS100", "C02", 1);
    
    if (*earlierBus < *laterBus) {
        std::cout << "\nEarlier bus reservation comes before later bus reservation (by date)." << std::endl;
    } else {
        std::cout << "\nDate comparison failed." << std::endl;
    }

    // Compare one train reservation and one flight reservation  
    std::cout << "\n=== 7. Compare Reservation ===" << std::endl;
    TrainReservation* trainReserv = new TrainReservation("Train User", 4001, "2025-09-20", "Seoul", "Busan", "KTX301", 1, "1A", "Economy");
    FlightReservation* flightReserv = new FlightReservation("Flight User", 4002, "2025-09-25", "Seoul", "Busan", "KE123", "A", "15C", false);
    
    // Cast to base class for comparison (using Reservation's date comparison)
    Reservation* trainBase = trainReserv;
    Reservation* flightBase = flightReserv;
    
    if (*trainBase < *flightBase) {
        std::cout << "Train reservation is earlier than flight reservation (by date)." << std::endl;
    } else if (*trainBase > *flightBase) {
        std::cout << "Train reservation is later than flight reservation (by date)." << std::endl;
    } else {
        std::cout << "Train and flight reservations are on the same date." << std::endl;
    }

    // Delete a reservation
    std::cout << "\n=== 8. Delete  ===" << std::endl;
    std::cout << "\nDeleting the train reservation..." << std::endl;
    reservationManager.delete_reservation( TrainReservation("Jane Smith", 1002, "2025-09-01", "Seoul", "Daegu", "KTX101", 1, "1A", "First Class"));
    std::cout << "\nAfter deletion:" << std::endl;
    reservationManager.print_all();

    // Call destructor
    std::cout << "\n=== 9. After Destruction ===" << std::endl;
    reservationManager.~ReservationManager();
    std::cout << "\nAfter destruction:" << std::endl;
    reservationManager.print_all();

    return 0;
}