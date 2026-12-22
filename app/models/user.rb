class User < ApplicationRecord
  # Include default devise modules. Others available are:
  # :confirmable, :lockable, :timeoutable, :trackable and :omniauthable
  devise :database_authenticatable, :registerable,
         :recoverable, :rememberable, :validatable

  STAFF = 'staff'
  ADMIN = 'admin'
  ROLES = [STAFF, ADMIN].freeze

  validates :role, inclusion: { in: ROLES }

  scope :awaiting_approval, -> { where(approved_at: nil, active: true) }

  def admin?
    role == ADMIN
  end

  def approved?
    approved_at.present?
  end

  def approve!
    update!(approved_at: Time.current) unless approved?
  end

  def active_for_authentication?
    super && active? && approved?
  end

  def inactive_message
    return :deactivated unless active?

    approved? ? super : :awaiting_approval
  end
end
