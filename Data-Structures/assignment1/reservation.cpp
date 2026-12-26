#include "reservation.h"
#include <iostream>


Reservation::Reservation(const std::string& name, int resv_id, const std::string& date,
                         const std::string& origin, const std::string& destination)
    : name(name), resv_id(resv_id), date(date), origin(origin), destination(destination) {}

Reservation::~Reservation() {}

bool Reservation::operator==(const Reservation& other) const {
    return resv_id == other.resv_id &&
           name == other.name &&
           date == other.date &&
           origin == other.origin &&
           destination == other.destination;
}

bool Reservation::operator<(const Reservation& other) const {
    return date < other.date;
}
bool Reservation::operator>(const Reservation& other) const {
    return date > other.date;
}
bool Reservation::operator<=(const Reservation& other) const {
    return !(*this > other);
}
bool Reservation::operator>=(const Reservation& other) const {
    return !(*this < other);
}


BusReservation::BusReservation(const std::string& name, int resv_id, const std::string& date,
                               const std::string& origin, const std::string& destination,
                               const std::string& bus_no, const std::string& seat, int rest_stops_count)
    : Reservation(name, resv_id, date, origin, destination),
      bus_no(bus_no), seat(seat), rest_stops_count(rest_stops_count) {}

BusReservation::~BusReservation() {}

void BusReservation::getInfo() const {
    std::cout << "Bus [ID: " << resv_id << "], Name: " << name
              << ", Date: " << date << ", Route: " << origin << "->" << destination
              << ", Bus No: " << bus_no << ", Seat: " << seat
              << ", Rest Stops Count: " << rest_stops_count << std::endl;
}


TrainReservation::TrainReservation(const std::string& name, int resv_id, const std::string& date,
                                   const std::string& origin, const std::string& destination,
                                   const std::string& train_no, int car, const std::string& seat,
                                   const std::string& seat_class)
    : Reservation(name, resv_id, date, origin, destination),
      train_no(train_no), car(car), seat(seat), seat_class(seat_class) {}

TrainReservation::~TrainReservation() {}

void TrainReservation::getInfo() const {
    std::cout << "Train [ID: " << resv_id << "], Name: " << name
              << ", Date: " << date << ", Route: " << origin << "->" << destination
              << ", Train No: " << train_no << ", Car: " << car
              << ", Seat: " << seat << ", Class: " << seat_class << std::endl;
}

bool TrainReservation::operator<(const TrainReservation& other) const {
    if (seat_class != other.seat_class) {
        return seat_class == "Economy" && other.seat_class == "First Class";
    }
    return date < other.date;
}
bool TrainReservation::operator>(const TrainReservation& other) const {
    if (seat_class != other.seat_class) {
        return seat_class == "First Class" && other.seat_class == "Economy";
    }
    return date > other.date;
}
bool TrainReservation::operator<=(const TrainReservation& other) const {
    return !(*this > other);
}
bool TrainReservation::operator>=(const TrainReservation& other) const {
    return !(*this < other);
}


FlightReservation::FlightReservation(const std::string& name, int resv_id, const std::string& date,
                                     const std::string& origin, const std::string& destination,
                                     const std::string& flight_no, const std::string& class_type,
                                     const std::string& seat, bool meal_service)
    : Reservation(name, resv_id, date, origin, destination),
      flight_no(flight_no), class_type(class_type), seat(seat), meal_service(meal_service) {}

FlightReservation::~FlightReservation() {}

void FlightReservation::getInfo() const {
    std::cout << "Flight [ID: " << resv_id << "], Name: " << name
              << ", Date: " << date << ", Route: " << origin << "->" << destination
              << ", Flight No: " << flight_no << ", Class: " << class_type
              << ", Seat: " << seat << ", Meal: " << (meal_service ? "Yes" : "No") << std::endl;
}

bool FlightReservation::operator<(const FlightReservation& other) const {
    if (class_type != other.class_type) {
        return class_type < other.class_type; 
    }
    return date < other.date;
}
bool FlightReservation::operator>(const FlightReservation& other) const {
    if (class_type != other.class_type) {
        return class_type > other.class_type;
    }
    return date > other.date;
}
bool FlightReservation::operator<=(const FlightReservation& other) const {
    return !(*this > other);
}
bool FlightReservation::operator>=(const FlightReservation& other) const {
    return !(*this < other);
}
