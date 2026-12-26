#include "manager.h"
#include <iostream>

/* Write your code here */

ReservationManager::ReservationManager() : count(0) {
    for (int i = 0; i < MAX_RESERVATIONS; ++i) {
        reservations[i] = nullptr;
    }
}

ReservationManager::~ReservationManager() {
    for (int i = 0; i < count; ++i) {
        delete reservations[i];
        reservations[i] = nullptr;
    }
    count = 0;
}

void ReservationManager::add_reservation(Reservation* reservation) {
    for (int i = 0; i < count; ++i) {
        if (*reservations[i] == *reservation) {
            throw DuplicateReservation(reservation);
        }
    }
    if (count >= MAX_RESERVATIONS) return;
    reservations[count++] = reservation;
}

bool ReservationManager::compare_reservation(int index, const Reservation& other) const {
    if (index < 0 || index >= count) return false;
    return *reservations[index] == other;
}

Reservation* ReservationManager::find_reservation(const Reservation& reservation) const {
    for (int i = 0; i < count; ++i) {
        if (*reservations[i] == reservation) {
            return reservations[i];
        }
    }
    return nullptr;
}

void ReservationManager::delete_reservation(const Reservation& reservation) {
    for (int i = 0; i < count; ++i) {
        if (*reservations[i] == reservation) {
            delete reservations[i];
            for (int j = i; j < count - 1; ++j) {
                reservations[j] = reservations[j + 1];
            }
            reservations[count - 1] = nullptr;
            --count;
            return;
        }
    }
}


void ReservationManager::print_all() const {
    if(!count) return;
    for (int i = 0; i < count; ++i) {
        reservations[i]->getInfo();
        if(i < count - 1) std::cout << "----------------------\n";
    }
}