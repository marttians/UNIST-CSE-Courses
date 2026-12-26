/* You cannot modify this file */
#ifndef MANAGER_H
#define MANAGER_H

#include "reservation.h"
#include <exception>

class DuplicateReservation : public std::exception {
    const Reservation* reservation;  // Pointer to the reservation that caused the exception
public:
    explicit DuplicateReservation(const Reservation* reservation)
        : reservation(reservation) {}

    const char* what() const noexcept override {
        return "Duplicate reservation found";
    }
    void getInfo() const {
        if (reservation) {
            reservation->getInfo();  // Directly call getInfo() on the reservation
        }
    }
};

class ReservationManager {
private:
    static const int MAX_RESERVATIONS = 300;
    Reservation* reservations[MAX_RESERVATIONS];
    int count;

public:
    // Constructor
    ReservationManager();
    
    // Destructor
    ~ReservationManager();
    
    // Main functionalities
    void add_reservation(Reservation* reservation);
    bool compare_reservation(int index, const Reservation& other) const;
    Reservation* find_reservation(const Reservation& reservation) const;
    void delete_reservation(const Reservation& reservation);
    void print_all() const;
    
    // Helper functions
    int get_count() const { return count; }
};

#endif